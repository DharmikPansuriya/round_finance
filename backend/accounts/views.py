from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Any, Dict

from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import generics, pagination, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .audit import record_audit_event
from .models import Account, AuditLog, Connection, Transaction as TransactionModel
from .provider import get_provider, is_plaid_enabled
from .serializers import AccountSerializer, TransactionSerializer

DEFAULT_USER_USERNAME = getattr(settings, "DEFAULT_DEMO_USERNAME", "demo")
UserModel = get_user_model()

logger = logging.getLogger(__name__)

FX_RATES_TO_GBP = {
    "GBP": Decimal("1"),
    "USD": Decimal("0.79"),
    "EUR": Decimal("0.86"),
    "INR": Decimal("0.0095"),
    "CAD": Decimal("0.58"),
    "AUD": Decimal("0.52"),
}


def convert_currency(amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
    if amount is None:
        return Decimal("0")

    source = (from_currency or "").upper() or "GBP"
    target = (to_currency or "").upper() or "GBP"

    if source == target:
        return amount

    source_rate = FX_RATES_TO_GBP.get(source)
    target_rate = FX_RATES_TO_GBP.get(target)

    if not source_rate or not target_rate or source_rate == 0 or target_rate == 0:
        return amount

    amount_in_gbp = amount * source_rate
    return amount_in_gbp / target_rate


@dataclass
class SummaryMetrics:
    as_of: datetime
    primary_currency: str
    total_available: Decimal
    total_current: Decimal
    account_count: int
    monthly_inflow: Decimal
    monthly_outflow: Decimal
    last_synced_at: datetime | None

    def to_response(self) -> Dict[str, Any]:
        return {
            "as_of": self.as_of.isoformat(),
            "primary_currency": self.primary_currency,
            "total_balance_available": float(self.total_available),
            "total_balance_current": float(self.total_current),
            "account_count": self.account_count,
            "monthly_inflow": float(self.monthly_inflow),
            "monthly_outflow": float(self.monthly_outflow),
            "last_synced_at": self.last_synced_at.isoformat() if self.last_synced_at else None,
        }


def _get_primary_currency(accounts: list[Account]) -> str:
    if not accounts:
        return "GBP"
    currency = accounts[0].currency or "GBP"
    return currency or "GBP"


def _aggregate_account_balances(
    accounts: list[Account], primary_currency: str
) -> tuple[Decimal, Decimal, datetime | None]:
    total_available = Decimal("0")
    total_current = Decimal("0")
    last_synced_at: datetime | None = None

    for account in accounts:
        currency = account.currency or "GBP"
        if account.balance_available is not None:
            total_available += convert_currency(
                Decimal(account.balance_available), currency, primary_currency
            )

        if account.balance_current is not None:
            total_current += convert_currency(
                Decimal(account.balance_current), currency, primary_currency
            )

        if account.last_synced_at and (
            last_synced_at is None or account.last_synced_at > last_synced_at
        ):
            last_synced_at = account.last_synced_at

    return total_available, total_current, last_synced_at


def _compute_cashflow(
    user: UserModel, since: datetime, primary_currency: str
) -> tuple[Decimal, Decimal]:
    inflow = Decimal("0")
    outflow = Decimal("0")
    txns = TransactionModel.objects.filter(user=user, posted_at__gte=since).values(
        "amount", "currency"
    )
    for row in txns:
        amount = Decimal(row["amount"])
        txn_currency = row.get("currency") or primary_currency
        amount_converted = convert_currency(amount, txn_currency, primary_currency)
        if amount > 0:
            inflow += amount_converted
        else:
            outflow += abs(amount_converted)
    return inflow, outflow


def compute_summary_metrics(user: UserModel) -> SummaryMetrics:
    now = timezone.now()
    accounts = list(
        Account.objects.filter(user=user)
        .select_related("connection")
        .order_by("id")
    )
    primary_currency = _get_primary_currency(accounts)
    total_available, total_current, last_synced_at = _aggregate_account_balances(
        accounts, primary_currency
    )
    monthly_inflow, monthly_outflow = _compute_cashflow(
        user, now - timedelta(days=30), primary_currency
    )
    return SummaryMetrics(
        as_of=now,
        primary_currency=primary_currency,
        total_available=total_available,
        total_current=total_current,
        account_count=len(accounts),
        monthly_inflow=monthly_inflow,
        monthly_outflow=monthly_outflow,
        last_synced_at=last_synced_at,
    )


def _parse_plaid_timestamp(value: Any, fallback: datetime) -> datetime:
    """Normalize Plaid transaction timestamps into aware datetimes."""
    if isinstance(value, str):
        parsed = date_parser.isoparse(value)
        return parsed if not timezone.is_naive(parsed) else timezone.make_aware(parsed)
    if isinstance(value, datetime):
        return value if not timezone.is_naive(value) else timezone.make_aware(value)
    if isinstance(value, date):
        naive_dt = datetime.combine(value, datetime.min.time())
        return timezone.make_aware(naive_dt)
    return fallback


def _sync_connection_data(connection: Connection, provider) -> tuple[int, int]:
    """
    Fetch the latest balances and transactions for a connection in a reusable way.

    Returns a tuple of the number of account records updated and transactions synced.
    """
    now = timezone.now()
    user = connection.user

    accounts_payload = provider.accounts_balance(connection.access_token)
    accounts_synced = 0
    for payload in accounts_payload:
        Account.objects.update_or_create(
            connection=connection,
            provider_account_id=payload["provider_account_id"],
            defaults={
                "user": user,
                "name": payload.get("name") or "Account",
                "type": payload.get("subtype") or payload.get("type") or "other",
                "currency": payload.get("currency") or "GBP",
                "balance_available": payload.get("balance_available"),
                "balance_current": payload.get("balance_current"),
                "last_synced_at": now,
                "account_mask": payload.get("mask") or "",
            },
        )
        accounts_synced += 1

    account_by_provider_id = {
        acc.provider_account_id: acc
        for acc in Account.objects.filter(connection=connection)
    }

    transactions_payload, cursor = provider.transactions_sync(
        connection.access_token, connection.cursor
    )

    transactions_synced = 0
    for payload in transactions_payload:
        posted_at_dt = _parse_plaid_timestamp(payload.get("posted_at"), now)
        account_obj = account_by_provider_id.get(payload["account_id"])
        if not account_obj:
            continue

        TransactionModel.objects.update_or_create(
            account=account_obj,
            provider_tx_id=payload["provider_tx_id"],
            defaults={
                "user": user,
                "posted_at": posted_at_dt,
                "description": payload.get("description") or "",
                "payment_channel": payload.get("payment_channel") or "",
                "transaction_type": payload.get("transaction_type") or "",
                "amount": Decimal(str(payload.get("amount", 0))),
                "currency": payload.get("currency") or "GBP",
                "category": payload.get("category") or "",
            },
        )
        transactions_synced += 1

    connection.cursor = cursor
    connection.last_synced_at = now
    connection.status = Connection.STATUS_ACTIVE
    connection.save(update_fields=["cursor", "last_synced_at", "status", "updated_at"])

    return accounts_synced, transactions_synced


def _daily_cashflow_series(
    user: UserModel,
    primary_currency: str,
    days: int = 30,
) -> list[Dict[str, Any]]:
    today = timezone.now().date()
    start_date = today - timedelta(days=days - 1)
    txns = TransactionModel.objects.filter(
        user=user, posted_at__date__gte=start_date
    ).values("posted_at", "amount", "currency")

    daily_totals: Dict[datetime.date, Dict[str, Decimal]] = defaultdict(
        lambda: {"inflow": Decimal("0"), "outflow": Decimal("0")}
    )

    for row in txns:
        posted_at = _parse_plaid_timestamp(row["posted_at"], fallback=timezone.now())
        day = posted_at.date()
        amount = Decimal(row["amount"])
        txn_currency = row.get("currency") or primary_currency
        amount_converted = convert_currency(amount, txn_currency, primary_currency)
        if amount > 0:
            daily_totals[day]["inflow"] += amount_converted
        else:
            daily_totals[day]["outflow"] += abs(amount_converted)
    series = []
    current = start_date
    while current <= today:
        inflow = daily_totals[current]["inflow"]
        outflow = daily_totals[current]["outflow"]
        series.append(
            {
                "date": current.isoformat(),
                "inflow": float(inflow),
                "outflow": float(outflow),
                "net": float(inflow - outflow),
            }
        )
        current += timedelta(days=1)
    return series


def _weekly_cashflow_series(
    user: UserModel,
    primary_currency: str,
    weeks: int = 12,
) -> list[Dict[str, Any]]:
    since = timezone.now().date() - timedelta(weeks=weeks)
    txns = TransactionModel.objects.filter(
        user=user, posted_at__date__gte=since
    ).values("posted_at", "amount", "currency")

    weekly_totals: Dict[datetime.date, Dict[str, Decimal]] = defaultdict(
        lambda: {"inflow": Decimal("0"), "outflow": Decimal("0")}
    )

    for row in txns:
        posted_at = _parse_plaid_timestamp(row["posted_at"], fallback=timezone.now())
        day = posted_at.date()
        week_start = day - timedelta(days=day.weekday())
        amount = Decimal(row["amount"])
        txn_currency = row.get("currency") or primary_currency
        amount_converted = convert_currency(amount, txn_currency, primary_currency)
        if amount > 0:
            weekly_totals[week_start]["inflow"] += amount_converted
        else:
            weekly_totals[week_start]["outflow"] += abs(amount_converted)

    series = []
    for week_start in sorted(weekly_totals.keys()):
        inflow = weekly_totals[week_start]["inflow"]
        outflow = weekly_totals[week_start]["outflow"]
        series.append(
            {
                "week_start": week_start.isoformat(),
                "inflow": float(inflow),
                "outflow": float(outflow),
                "net": float(inflow - outflow),
            }
        )
    return series


def _monthly_cashflow_series(
    user: UserModel,
    primary_currency: str,
    months: int = 6,
) -> list[Dict[str, Any]]:
    today = timezone.now().date()
    current_month_start = today.replace(day=1)
    start_month = (current_month_start - relativedelta(months=months - 1)).replace(day=1)

    txns = TransactionModel.objects.filter(
        user=user, posted_at__date__gte=start_month
    ).values("posted_at", "amount", "currency")

    monthly_totals: Dict[datetime.date, Dict[str, Decimal]] = defaultdict(
        lambda: {"inflow": Decimal("0"), "outflow": Decimal("0")}
    )

    for row in txns:
        posted_at = _parse_plaid_timestamp(row["posted_at"], fallback=timezone.now())
        month_start = posted_at.date().replace(day=1)
        amount = Decimal(row["amount"])
        txn_currency = row.get("currency") or primary_currency
        amount_converted = convert_currency(amount, txn_currency, primary_currency)
        if amount > 0:
            monthly_totals[month_start]["inflow"] += amount_converted
        else:
            monthly_totals[month_start]["outflow"] += abs(amount_converted)

    series = []
    current = start_month
    while current <= current_month_start:
        inflow = monthly_totals[current]["inflow"]
        outflow = monthly_totals[current]["outflow"]
        series.append(
            {
                "month_start": current.isoformat(),
                "inflow": float(inflow),
                "outflow": float(outflow),
                "net": float(inflow - outflow),
            }
        )
        current = (current + relativedelta(months=1)).replace(day=1)
    return series


def _runway_projection_series(
    total_available: Decimal,
    average_daily_burn: Decimal,
    primary_currency: str,
    days: int = 30,
) -> list[Dict[str, Any]]:
    today = timezone.now().date()
    projection = []

    if average_daily_burn <= 0:
        projection.append(
            {
                "date": today.isoformat(),
                "projected_cash": float(total_available),
                "primary_currency": primary_currency,
            }
        )
        return projection

    cash = total_available
    for offset in range(days + 1):
        target_date = today + timedelta(days=offset)
        projection.append(
            {
                "date": target_date.isoformat(),
                "projected_cash": float(cash if cash > 0 else Decimal("0")),
                "primary_currency": primary_currency,
            }
        )
        cash -= average_daily_burn
        if cash <= 0:
            cash = Decimal("0")
    return projection

class TransactionPagination(pagination.PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 200


def get_user_from_request(request: Request) -> UserModel:
    username = request.headers.get("X-Demo-User", DEFAULT_USER_USERNAME).strip() or DEFAULT_USER_USERNAME
    defaults = {
        "is_active": True,
    }
    try:
        user, created = UserModel.objects.get_or_create(username=username, defaults=defaults)
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        return user
    except IntegrityError:
        return UserModel.objects.get(username=username)


class PlaidLinkTokenCreateView(APIView):
    def post(self, request: Request) -> Response:
        if not is_plaid_enabled():
            logger.error("Plaid credentials are not configured; cannot create link token.")
            return Response(
                {
                    "detail": (
                        "Plaid integration is not configured. "
                        "Set PLAID_CLIENT_ID and PLAID_SECRET in the backend environment."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        user = get_user_from_request(request)
        try:
            provider = get_provider()
        except Exception as exc:  # noqa: broad-except
            logger.exception("Plaid provider could not be initialized.")
            return Response(
                {
                    "detail": (
                        "Plaid provider could not be initialized. "
                        "Double-check client credentials, environment, and webhook settings."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        try:
            link_token = provider.create_link_token(user_id=str(user.pk))
        except Exception as exc:  # noqa: broad-except
            logger.exception("Failed to create Plaid link token.")
            record_audit_event(
                user,
                AuditLog.ACTION_LINK_INITIATED,
                {
                    "provider": "plaid",
                    "status": "error",
                    "detail": str(exc),
                },
            )
            return Response(
                {
                    "detail": (
                        "Unable to start Plaid link flow. "
                        "Verify Plaid credentials and optional webhook configuration."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        record_audit_event(
            user,
            AuditLog.ACTION_LINK_INITIATED,
            {"provider": "plaid"},
        )
        return Response({"link_token": link_token})


class PlaidExchangeView(APIView):
    def post(self, request: Request) -> Response:
        user = get_user_from_request(request)
        public_token = request.data.get("public_token")
        if not public_token:
            return Response({"detail": "public_token is required"}, status=status.HTTP_400_BAD_REQUEST)

        provider = get_provider()
        exchange = provider.exchange_public_token(public_token)
        access_token = exchange["access_token"]
        item_id = exchange.get("item_id") or f"{access_token[:8]}-item"

        provider_name = "plaid" if is_plaid_enabled() else "mock"
        institution_name = exchange.get("institution_name") or provider_name.capitalize()

        with transaction.atomic():
            connection, _ = Connection.objects.update_or_create(
                user=user,
                item_id=item_id,
                defaults={
                    "provider": provider_name,
                    "institution_id": exchange.get("institution_id", ""),
                    "institution_name": institution_name,
                    "institution_logo": exchange.get("institution_logo", ""),
                    "institution_url": exchange.get("institution_url", ""),
                    "access_token": access_token,
                    "status": Connection.STATUS_ACTIVE,
                    "cursor": None,
                },
            )

            _, transactions_synced = _sync_connection_data(connection, provider)

        record_audit_event(
            user,
            AuditLog.ACTION_LINK_COMPLETED,
            {
                "connection_id": str(connection.id),
                "provider": provider_name,
                "institution_id": exchange.get("institution_id", ""),
                "institution_name": institution_name,
                "transactions_synced": transactions_synced,
            },
        )

        return Response({"status": "linked", "transactions_synced": transactions_synced})


class AccountsListView(generics.ListAPIView):
    serializer_class = AccountSerializer

    def get_queryset(self):
        user = get_user_from_request(self.request)
        return Account.objects.filter(user=user).select_related("connection")


class TransactionsListView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    pagination_class = TransactionPagination

    def get_queryset(self):
        user = get_user_from_request(self.request)
        queryset = TransactionModel.objects.filter(user=user).select_related("account")

        account_id = self.request.query_params.get("account_id")
        if account_id:
            queryset = queryset.filter(account_id=account_id)
        return queryset


def compute_stats_payload(user: UserModel) -> Dict[str, Any]:
    summary = compute_summary_metrics(user)
    now = summary.as_of
    primary_currency = summary.primary_currency

    since_90 = now - timedelta(days=90)
    inflow_90, outflow_90 = _compute_cashflow(user, since_90, primary_currency)
    net_outflow_90 = outflow_90 - inflow_90
    average_daily_burn = (
        net_outflow_90 / Decimal("90") if net_outflow_90 > 0 else Decimal("0")
    )
    runway_days = (
        float(summary.total_available / average_daily_burn)
        if average_daily_burn > 0
        else None
    )

    daily_cashflow = _daily_cashflow_series(user, primary_currency, days=30)
    weekly_cashflow = _weekly_cashflow_series(user, primary_currency, weeks=12)
    monthly_cashflow = _monthly_cashflow_series(user, primary_currency, months=6)
    runway_projection = _runway_projection_series(
        summary.total_available, average_daily_burn, primary_currency, days=30
    )

    analytics = {
        "runway_days": runway_days,
        "average_daily_burn": float(average_daily_burn),
        "net_outflow_90": float(net_outflow_90),
        "daily_cashflow": daily_cashflow,
        "weekly_cashflow": weekly_cashflow,
        "monthly_cashflow": monthly_cashflow,
        "runway_projection": runway_projection,
    }

    summary_payload = summary.to_response()
    return {"summary": summary_payload, "analytics": analytics}


class SummaryView(APIView):
    def get(self, request: Request) -> Response:
        user = get_user_from_request(request)
        summary = compute_summary_metrics(user)
        return Response(summary.to_response())


class StatsView(APIView):
    def get(self, request: Request) -> Response:
        user = get_user_from_request(request)
        payload = compute_stats_payload(user)
        return Response(payload)


class SyncAllView(APIView):
    def post(self, request: Request) -> Response:
        user = get_user_from_request(request)
        provider = get_provider()
        connections = Connection.objects.filter(user=user, status=Connection.STATUS_ACTIVE)

        if not connections.exists():
            record_audit_event(
                user,
                AuditLog.ACTION_SYNC_FAILED,
                {
                    "status": "idle",
                    "reason": "no_active_connections",
                },
            )
            return Response(
                {
                    "status": "idle",
                    "accounts_updated": 0,
                    "transactions_updated": 0,
                }
            )
        synced_accounts = 0
        synced_transactions = 0

        record_audit_event(user, AuditLog.ACTION_SYNC_STARTED, {"connections": connections.count()})

        try:
            with transaction.atomic():
                connections = Connection.objects.filter(user=user, status=Connection.STATUS_ACTIVE)
                for connection in connections.select_related("user"):
                    accounts_updated, transactions_updated = _sync_connection_data(connection, provider)
                    synced_accounts += accounts_updated
                    synced_transactions += transactions_updated
        except Exception as exc:  # noqa: broad-except
            logger.exception("Manual sync failed.")
            record_audit_event(
                user,
                AuditLog.ACTION_SYNC_FAILED,
                {
                    "status": "error",
                    "detail": str(exc),
                },
            )
            return Response(
                {
                    "status": "error",
                    "detail": "Unable to complete sync. Please try again later.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        record_audit_event(
            user,
            AuditLog.ACTION_SYNC_SUCCEEDED,
            {
                "accounts_updated": synced_accounts,
                "transactions_updated": synced_transactions,
            },
        )

        return Response(
            {
                "status": "synced",
                "accounts_updated": synced_accounts,
                "transactions_updated": synced_transactions,
            }
        )