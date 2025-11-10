from django.urls import path

from .views import (
    AccountsListView,
    PlaidExchangeView,
    PlaidLinkTokenCreateView,
    StatsView,
    SummaryView,
    SyncAllView,
    TransactionsListView,
)


urlpatterns = [
    path("plaid/link_token/create", PlaidLinkTokenCreateView.as_view(), name="plaid-link-token"),
    path("plaid/exchange", PlaidExchangeView.as_view(), name="plaid-exchange"),
    path("accounts", AccountsListView.as_view(), name="accounts-list"),
    path("transactions", TransactionsListView.as_view(), name="transactions-list"),
    path("summary", SummaryView.as_view(), name="summary"),
    path("stats", StatsView.as_view(), name="stats"),
    path("sync", SyncAllView.as_view(), name="sync-all"),
]

