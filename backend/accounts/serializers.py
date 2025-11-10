from __future__ import annotations

from rest_framework import serializers

from .models import Account, Connection, SyncJob, Transaction


class AccountSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="connection.institution_name", read_only=True)
    provider = serializers.CharField(source="connection.provider", read_only=True)
    balance_available = serializers.DecimalField(
        max_digits=12, decimal_places=2, allow_null=True, coerce_to_string=False
    )
    balance_current = serializers.DecimalField(
        max_digits=12, decimal_places=2, allow_null=True, coerce_to_string=False
    )

    class Meta:
        model = Account
        fields = [
            "id",
            "account_mask",
            "name",
            "currency",
            "balance_available",
            "balance_current",
            "institution_name",
            "provider",
            "last_synced_at",
        ]


class TransactionSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, coerce_to_string=False
    )
    user_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Transaction
        fields = [
            "id",
            "user_id",
            "account",
            "account_name",
            "provider_tx_id",
            "posted_at",
            "description",
            "payment_channel",
            "transaction_type",
            "amount",
            "currency",
            "category",
        ]


class ConnectionSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Connection
        fields = [
            "id",
            "user_id",
            "provider",
            "institution_id",
            "institution_name",
            "institution_logo",
            "institution_url",
            "item_id",
            "status",
            "last_synced_at",
        ]


class SyncJobSerializer(serializers.ModelSerializer):
    connection = ConnectionSerializer(read_only=True)
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = SyncJob
        fields = ["id", "user_id", "connection", "started_at", "finished_at", "status", "error"]

