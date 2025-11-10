from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from django.conf import settings

logger = logging.getLogger(__name__)


def is_plaid_enabled() -> bool:
    return bool(settings.PLAID_CLIENT_ID and settings.PLAID_SECRET)


class ProviderProtocol:
    def create_link_token(self, user_id: str = "demo") -> str:
        raise NotImplementedError

    def exchange_public_token(self, public_token: str) -> Dict[str, Any]:
        raise NotImplementedError

    def accounts_balance(self, access_token: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def transactions_sync(
        self, access_token: str, cursor: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        raise NotImplementedError


class PlaidProvider(ProviderProtocol):
    def __init__(self) -> None:
        try:
            from plaid import ApiClient
            from plaid.api import plaid_api
            from plaid.configuration import Configuration
            from plaid.model.country_code import CountryCode
            from plaid.model.products import Products
        except ImportError as exc:
            raise RuntimeError("plaid-python is required for PlaidProvider") from exc

        env = settings.PLAID_ENV or "sandbox"
        base_urls = {
            "sandbox": "https://sandbox.plaid.com",
            "development": "https://development.plaid.com",
            "production": "https://production.plaid.com",
        }
        base_url = base_urls.get(env, "https://sandbox.plaid.com")

        configuration = Configuration(
            host=base_url,
            api_key={
                "clientId": settings.PLAID_CLIENT_ID,
                "secret": settings.PLAID_SECRET,
            },
        )

        api_client = ApiClient(configuration=configuration)
        self.client = plaid_api.PlaidApi(api_client)
        self.CountryCode = CountryCode
        self.Products = Products

    def _country_enum(self, code: str):
        code_upper = code.strip().upper()
        if hasattr(self.CountryCode, code_upper):
            return getattr(self.CountryCode, code_upper)
        return self.CountryCode(code_upper)

    def _product_enum(self, product: str):
        product_clean = product.strip()
        product_upper = product_clean.upper()
        if hasattr(self.Products, product_upper):
            return getattr(self.Products, product_upper)
        return self.Products(product_clean.lower())

    def create_link_token(self, user_id: str = "demo") -> str:
        from plaid.model.link_token_create_request import LinkTokenCreateRequest
        from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser

        country_codes = [self._country_enum(code) for code in settings.PLAID_COUNTRY_CODES]
        products = [self._product_enum(product) for product in settings.PLAID_PRODUCTS]

        request_payload = {
            "user": LinkTokenCreateRequestUser(client_user_id=user_id),
            "client_name": "Round Assignment",
            "products": products,
            "country_codes": country_codes,
            "language": "en",
        }

        webhook_url = getattr(settings, "PLAID_WEBHOOK_URL", "").strip()
        if webhook_url:
            request_payload["webhook"] = webhook_url

        redirect_uri = getattr(settings, "PLAID_REDIRECT_URI", "").strip()
        if redirect_uri:
            request_payload["redirect_uri"] = redirect_uri

        sanitized_payload = {key: value for key, value in request_payload.items() if value is not None}

        request = LinkTokenCreateRequest(**sanitized_payload)
        response = self.client.link_token_create(request)
        return response["link_token"]

    def exchange_public_token(self, public_token: str) -> Dict[str, Any]:
        from plaid.model.institutions_get_by_id_request import InstitutionsGetByIdRequest
        from plaid.model.item_get_request import ItemGetRequest
        from plaid.model.item_public_token_exchange_request import (
            ItemPublicTokenExchangeRequest,
        )

        exchange_request = ItemPublicTokenExchangeRequest(public_token=public_token)
        exchange_response = self.client.item_public_token_exchange(exchange_request)
        access_token = exchange_response["access_token"]
        item_id = exchange_response["item_id"]

        institution_id = ""
        institution_name = ""
        institution_logo = ""
        institution_url = ""

        try:
            item_request = ItemGetRequest(access_token=access_token)
            item_response = self.client.item_get(item_request)
            institution_id = item_response["item"].get("institution_id") or ""

            if institution_id:
                inst_request = InstitutionsGetByIdRequest(
                    institution_id=institution_id,
                    country_codes=[
                        self._country_enum(code) for code in settings.PLAID_COUNTRY_CODES
                    ],
                )
                inst_response = self.client.institutions_get_by_id(inst_request)
                institution = inst_response.get("institution", {})
                institution_name = institution.get("name") or ""
                institution_logo = institution.get("logo") or ""
                institution_url = institution.get("url") or ""
        except Exception:  # noqa: broad-except
            logger.exception("Failed to fetch Plaid institution metadata for item %s", item_id)

        return {
            "access_token": access_token,
            "item_id": item_id,
            "institution_id": institution_id,
            "institution_name": institution_name,
            "institution_logo": institution_logo,
            "institution_url": institution_url,
        }

    def accounts_balance(self, access_token: str) -> List[Dict[str, Any]]:
        from plaid.model.accounts_balance_get_request import AccountsBalanceGetRequest

        request = AccountsBalanceGetRequest(access_token=access_token)
        response = self.client.accounts_balance_get(request)

        normalized = []
        mask_map: Dict[str, Optional[str]] = {}
        try:
            from plaid.model.auth_get_request import AuthGetRequest

            auth_request = AuthGetRequest(access_token=access_token)
            auth_response = self.client.auth_get(auth_request)
            for auth_account in auth_response.get("accounts", []):
                mask_map[auth_account["account_id"]] = auth_account.get("mask")
        except Exception:  # noqa: broad-except
            logger.exception("Failed to fetch account masks from Plaid auth endpoint")

        for account in response["accounts"]:
            balances = account["balances"]
            normalized.append(
                {
                    "provider_account_id": account["account_id"],
                    "name": account.get("name") or account.get("official_name"),
                    "type": account.get("type") or "other",
                    "subtype": account.get("subtype"),
                    "currency": balances.get("iso_currency_code") or "GBP",
                    "balance_available": balances.get("available"),
                    "balance_current": balances.get("current"),
                    "mask": mask_map.get(account["account_id"]),
                }
            )
        return normalized

    def _build_transactions_sync_request(
        self, access_token: str, cursor: Optional[str] = None
    ):
        from plaid.model.transactions_sync_request import TransactionsSyncRequest

        request_kwargs: Dict[str, Any] = {
            "access_token": access_token,
            "count": 500,
            "options": {"include_personal_finance_category": True},
        }
        if cursor:
            request_kwargs["cursor"] = cursor
        return TransactionsSyncRequest(**request_kwargs)

    @staticmethod
    def _normalize_transaction(txn: Dict[str, Any]) -> Dict[str, Any]:
        amount = float(txn["amount"])
        normalized_amount = -amount  # Plaid uses positive for outflow
        return {
            "provider_tx_id": txn["transaction_id"],
            "account_id": txn["account_id"],
            "posted_at": txn["date"],
            "description": txn.get("name") or txn.get("merchant_name") or "",
            "payment_channel": txn.get("payment_channel"),
            "transaction_type": txn.get("transaction_type"),
            "amount": normalized_amount,
            "currency": txn.get("iso_currency_code") or "GBP",
            "category": " > ".join(txn.get("category", []) or []),
        }

    def transactions_sync(
        self, access_token: str, cursor: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        request = self._build_transactions_sync_request(access_token, cursor)
        response = self.client.transactions_sync(request)

        transactions = [self._normalize_transaction(txn) for txn in response["added"] + response["modified"]]

        next_cursor = response.get("next_cursor")
        has_more = response.get("has_more", False)

        while has_more:
            request = self._build_transactions_sync_request(access_token, next_cursor)
            response = self.client.transactions_sync(request)
            transactions.extend(
                self._normalize_transaction(txn)
                for txn in response["added"] + response["modified"]
                )
            next_cursor = response.get("next_cursor")
            has_more = response.get("has_more", False)

        return transactions, next_cursor

def get_provider() -> ProviderProtocol:
    if is_plaid_enabled():
        try:
            return PlaidProvider()
        except Exception:
            logger.exception("Failed to initialize Plaid provider; falling back to mock provider.")
            raise
    raise RuntimeError("Plaid credentials are not configured.")

