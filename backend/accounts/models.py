from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from .fields import EncryptedTextField


class Connection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_ERROR = "error"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
        (STATUS_ERROR, "Error"),
    ]

    PROVIDER_PLAID = "plaid"
    PROVIDER_MOCK = "mock"

    PROVIDER_CHOICES = [
        (PROVIDER_PLAID, "Plaid"),
        (PROVIDER_MOCK, "Mock"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="connections",
    )
    provider = models.CharField(
        max_length=32,
        choices=PROVIDER_CHOICES,
        default=PROVIDER_PLAID,
    )
    item_id = models.CharField(max_length=255)
    institution_id = models.CharField(max_length=255, blank=True)
    institution_name = models.CharField(max_length=255, blank=True)
    institution_url = models.URLField(blank=True)
    institution_logo = models.URLField(blank=True)
    access_token = EncryptedTextField()
    status = models.CharField(
        max_length=32,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    cursor = EncryptedTextField(null=True, blank=True, allow_plaintext=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item_id"], name="unique_connection_item_per_user"
            )
        ]
        indexes = [
            models.Index(fields=["user", "status"], name="conn_user_status_idx"),
            models.Index(fields=["provider"], name="conn_provider_idx"),
            models.Index(fields=["last_synced_at"], name="conn_last_synced_idx"),
            models.Index(fields=["institution_id"], name="conn_institution_idx"),
        ]

    def mark_synced(self, cursor: str | None = None) -> None:
        self.last_synced_at = timezone.now()
        self.cursor = cursor
        self.status = self.STATUS_ACTIVE
        self.save(update_fields=["last_synced_at", "cursor", "status", "updated_at"])

    def __str__(self) -> str:
        return f"{self.user} → {self.item_id}"


class Account(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ACCOUNT_TYPES = [
        ("checking", "Checking"),
        ("savings", "Savings"),
        ("credit", "Credit"),
        ("loan", "Loan"),
        ("investment", "Investment"),
        ("other", "Other"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="accounts",
    )
    connection = models.ForeignKey(
        Connection,
        on_delete=models.CASCADE,
        related_name="accounts",
    )
    provider_account_id = models.CharField(max_length=255)
    account_mask = models.CharField(max_length=10, blank=True)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=64, choices=ACCOUNT_TYPES, default="other")
    currency = models.CharField(max_length=8, default="GBP")
    balance_available = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    balance_current = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["connection", "provider_account_id"],
                name="unique_account_per_connection",
            )
        ]
        indexes = [
            models.Index(fields=["user", "type"], name="acct_user_type_idx"),
            models.Index(fields=["connection", "last_synced_at"], name="acct_conn_synced_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.provider_account_id})"


class Transaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    provider_tx_id = models.CharField(max_length=255)
    posted_at = models.DateTimeField()
    description = models.CharField(max_length=512)
    payment_channel = models.CharField(max_length=32, blank=True)
    transaction_type = models.CharField(max_length=64, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=8, default="GBP")
    category = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-posted_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["account", "provider_tx_id"],
                name="unique_transaction_per_account",
            )
        ]
        indexes = [
            models.Index(fields=["user", "posted_at"], name="txn_user_posted_idx"),
            models.Index(fields=["account", "posted_at"], name="txn_account_posted_idx"),
            models.Index(fields=["provider_tx_id"], name="txn_provider_id_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.description} ({self.amount})"


class SyncJob(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    STATUS_PENDING = "pending"
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sync_jobs",
    )
    connection = models.ForeignKey(
        Connection,
        on_delete=models.CASCADE,
        related_name="sync_jobs",
    )
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="sync_user_status_idx"),
            models.Index(fields=["connection", "started_at"], name="sync_conn_started_idx"),
        ]

    def mark_success(self) -> None:
        self.status = self.STATUS_SUCCESS
        self.finished_at = timezone.now()
        self.error = ""
        self.save(update_fields=["status", "finished_at", "error"])

    def mark_failed(self, error: str) -> None:
        self.status = self.STATUS_FAILED
        self.finished_at = timezone.now()
        self.error = error[:2000]
        self.save(update_fields=["status", "finished_at", "error"])

    def __str__(self) -> str:
        return f"SyncJob({self.connection}, {self.status})"


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ACTION_LINK_INITIATED = "link_initiated"
    ACTION_LINK_COMPLETED = "link_completed"
    ACTION_SYNC_STARTED = "sync_started"
    ACTION_SYNC_SUCCEEDED = "sync_succeeded"
    ACTION_SYNC_FAILED = "sync_failed"

    ACTION_CHOICES = [
        (ACTION_LINK_INITIATED, "Plaid link initiated"),
        (ACTION_LINK_COMPLETED, "Plaid link completed"),
        (ACTION_SYNC_STARTED, "Sync started"),
        (ACTION_SYNC_SUCCEEDED, "Sync succeeded"),
        (ACTION_SYNC_FAILED, "Sync failed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=64, choices=ACTION_CHOICES)
    context = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["action"], name="audit_action_idx"),
            models.Index(fields=["created_at"], name="audit_created_idx"),
            models.Index(fields=["user", "created_at"], name="audit_user_created_idx"),
        ]

    def __str__(self) -> str:
        return f"AuditLog({self.action}, {self.created_at.isoformat()})"

