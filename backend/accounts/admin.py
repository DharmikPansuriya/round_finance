from django.contrib import admin

from .models import Account, AuditLog, Connection, SyncJob, Transaction


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "provider",
        "institution_name",
        "status",
        "last_synced_at",
        "updated_at",
    )
    list_filter = ("status", "provider")
    search_fields = ("user__username", "institution_name", "institution_id", "item_id")
    readonly_fields = ("created_at", "updated_at", "last_synced_at")
    exclude = ("access_token", "cursor")


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "connection", "balance_available", "balance_current")
    search_fields = ("name", "user__username", "provider_account_id")
    list_filter = ("currency", "type")
    readonly_fields = ("created_at", "updated_at", "last_synced_at")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("description", "user", "account", "amount", "posted_at")
    list_filter = ("currency",)
    search_fields = ("description", "provider_tx_id", "user__username")
    readonly_fields = ("created_at", "updated_at")


@admin.register(SyncJob)
class SyncJobAdmin(admin.ModelAdmin):
    list_display = ("connection", "user", "status", "started_at", "finished_at")
    list_filter = ("status",)
    readonly_fields = ("created_at", "started_at", "finished_at", "status", "error")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "created_at")
    list_filter = ("action",)
    search_fields = ("action", "user__username")
    readonly_fields = ("action", "user", "context", "created_at")
