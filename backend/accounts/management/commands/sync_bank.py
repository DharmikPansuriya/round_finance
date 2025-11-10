from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from dateutil import parser as date_parser
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import models, transaction
from django.utils import timezone

from accounts.audit import record_audit_event
from accounts.models import Account, AuditLog, Connection, SyncJob, Transaction
from accounts.provider import get_provider

UserModel = get_user_model()


class Command(BaseCommand):
    help = "Synchronize bank data for all active connections."

    def add_arguments(self, parser):
        parser.add_argument(
            "--hours",
            type=int,
            default=6,
            help="Only sync connections whose last sync was more than this many hours ago.",
        )
        parser.add_argument(
            "--user",
            help="Optional user id to scope the sync to a single user.",
        )

    def handle(self, *args, **options):
        hours = options["hours"]
        user_filter = options.get("user")

        provider = get_provider()
        now = timezone.now()
        threshold = now - timezone.timedelta(hours=hours)

        connections = Connection.objects.filter(status=Connection.STATUS_ACTIVE)
        if user_filter:
            try:
                user = UserModel.objects.get(pk=int(user_filter))
            except (ValueError, UserModel.DoesNotExist):
                try:
                    user = UserModel.objects.get(username=user_filter)
                except UserModel.DoesNotExist:
                    self.stdout.write(self.style.WARNING("No user matched provided identifier."))
                    return
            connections = connections.filter(user=user)
        connections = connections.filter(
            models.Q(last_synced_at__lt=threshold) | models.Q(last_synced_at__isnull=True)
        )

        if not connections.exists():
            self.stdout.write(self.style.WARNING("No connections require syncing."))
            return

        for connection in connections.select_related("user"):
            self.stdout.write(f"Syncing connection {connection.id} for user {connection.user}")
            record_audit_event(
                connection.user,
                AuditLog.ACTION_SYNC_STARTED,
                {"connection_id": str(connection.id), "provider": connection.provider},
            )
            job = SyncJob.objects.create(
                user=connection.user,
                connection=connection,
                status=SyncJob.STATUS_PENDING,
            )

            try:
                with transaction.atomic():
                    accounts_payload = provider.accounts_balance(connection.access_token)
                    for payload in accounts_payload:
                        account, _ = Account.objects.update_or_create(
                            connection=connection,
                            provider_account_id=payload["provider_account_id"],
                            defaults={
                                "user": connection.user,
                                "name": payload.get("name") or "Account",
                                "type": payload.get("subtype") or payload.get("type") or "other",
                                "currency": payload.get("currency") or "GBP",
                                "balance_available": payload.get("balance_available"),
                                "balance_current": payload.get("balance_current"),
                                "last_synced_at": now,
                            },
                        )

                    account_by_provider_id = {
                        acc.provider_account_id: acc
                        for acc in Account.objects.filter(connection=connection)
                    }

                    transactions_payload, cursor = provider.transactions_sync(
                        connection.access_token, connection.cursor
                    )

                    for payload in transactions_payload:
                        posted_at = payload.get("posted_at")
                        if isinstance(posted_at, str):
                            posted_at_dt = date_parser.isoparse(posted_at)
                            if timezone.is_naive(posted_at_dt):
                                posted_at_dt = timezone.make_aware(posted_at_dt, timezone.utc)
                        elif isinstance(posted_at, datetime):
                            posted_at_dt = posted_at
                        else:
                            posted_at_dt = now

                        account_obj = account_by_provider_id.get(payload["account_id"])
                        if not account_obj:
                            continue

                        Transaction.objects.update_or_create(
                            account=account_obj,
                            provider_tx_id=payload["provider_tx_id"],
                            defaults={
                                "user": connection.user,
                                "posted_at": posted_at_dt,
                                "description": payload.get("description") or "",
                                "amount": Decimal(str(payload.get("amount", 0))),
                                "currency": payload.get("currency") or "GBP",
                                "category": payload.get("category") or "",
                            },
                        )

                    connection.cursor = cursor
                    connection.last_synced_at = now
                    connection.status = Connection.STATUS_ACTIVE
                    connection.save(
                        update_fields=["cursor", "last_synced_at", "status", "updated_at"]
                    )

                job.mark_success()
                record_audit_event(
                    connection.user,
                    AuditLog.ACTION_SYNC_SUCCEEDED,
                    {"connection_id": str(connection.id), "provider": connection.provider},
                )
            except Exception as exc:  # pylint: disable=broad-except
                job.mark_failed(str(exc))
                connection.status = Connection.STATUS_ERROR
                connection.save(update_fields=["status", "updated_at"])
                self.stderr.write(self.style.ERROR(f"Sync failed for connection {connection.id}: {exc}"))
                record_audit_event(
                    connection.user,
                    AuditLog.ACTION_SYNC_FAILED,
                    {"connection_id": str(connection.id), "provider": connection.provider, "error": str(exc)},
                )
            else:
                self.stdout.write(self.style.SUCCESS(f"Synced connection {connection.id}"))

