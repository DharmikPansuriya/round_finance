from __future__ import annotations

import logging
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models

logger = logging.getLogger(__name__)


def _normalized_key(raw_key: str | bytes | None) -> Optional[bytes]:
    if not raw_key:
        return None
    key_bytes = raw_key.encode("utf-8") if isinstance(raw_key, str) else raw_key
    try:
        Fernet(key_bytes)  # Validate format
    except (ValueError, TypeError) as exc:
        raise ImproperlyConfigured("PLAID_ENCRYPTION_KEY is invalid.") from exc
    return key_bytes


def _get_fernet() -> Optional[Fernet]:
    key = getattr(settings, "PLAID_ENCRYPTION_KEY", None)
    try:
        normalized = _normalized_key(key)
    except ImproperlyConfigured:
        raise
    if not normalized:
        logger.warning("PLAID_ENCRYPTION_KEY not configured; sensitive fields stored in plaintext.")
        return None
    return Fernet(normalized)


class EncryptedTextField(models.TextField):
    """
    Minimal encrypted text field leveraging Fernet symmetric encryption.
    Values are transparently decrypted when accessed and stored with an `enc::` prefix.
    """

    prefix = "enc::"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._allow_plaintext = kwargs.pop("allow_plaintext", False)
        super().__init__(*args, **kwargs)

    def _ensure_fernet(self) -> Optional[Fernet]:
        try:
            fernet = _get_fernet()
        except ImproperlyConfigured:
            if self._allow_plaintext:
                return None
            raise
        if fernet is None and not self._allow_plaintext:
            raise ImproperlyConfigured(
                "PLAID_ENCRYPTION_KEY must be configured to store sensitive banking data."
            )
        return fernet

    def get_prep_value(self, value: Any) -> Any:
        value = super().get_prep_value(value)
        if value is None or value == "":
            return value
        if isinstance(value, str) and value.startswith(self.prefix):
            return value
        fernet = self._ensure_fernet()
        if fernet is None:
            return value
        token = fernet.encrypt(str(value).encode("utf-8")).decode("utf-8")
        return f"{self.prefix}{token}"

    def from_db_value(self, value: Any, expression: Any, connection: Any) -> Any:
        if value is None:
            return value
        if isinstance(value, str) and value.startswith(self.prefix):
            ciphertext = value[len(self.prefix) :]
        else:
            return value
        fernet = self._ensure_fernet()
        if fernet is None:
            return value
        try:
            decrypted = fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
            return decrypted
        except InvalidToken:
            logger.error("Failed to decrypt value for %s; returning raw ciphertext.", self.name)
            return value

    def to_python(self, value: Any) -> Any:
        if value is None:
            return value
        if isinstance(value, str) and not value.startswith(self.prefix):
            return value
        return self.from_db_value(value, None, None)

