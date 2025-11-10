"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  PlaidLinkError,
  PlaidLinkOnExit,
  PlaidLinkOnExitMetadata,
  PlaidLinkOnSuccess,
  usePlaidLink,
} from "react-plaid-link";

import { AccountsGrid } from "./components/dashboard/AccountsGrid";
import { AnalyticsSection } from "./components/dashboard/AnalyticsSection";
import { HeaderBar } from "./components/dashboard/HeaderBar";
import { Sidebar } from "./components/dashboard/Sidebar";
import { SummaryCards } from "./components/dashboard/SummaryCards";
import { TransactionsTable } from "./components/dashboard/TransactionsTable";
import { DEFAULT_USER, apiFetch } from "./api/client";
import { useDashboardData } from "./hooks/useDashboardData";
import { toNumber } from "./utils/formatters";

function PlaidLinkHandler({
  linkToken,
  openTrigger,
  onSuccess,
  onExit,
}: {
  linkToken: string;
  openTrigger: boolean;
  onSuccess: PlaidLinkOnSuccess;
  onExit: PlaidLinkOnExit;
}) {
  const { open, ready } = usePlaidLink({
    token: linkToken,
    onSuccess,
    onExit,
  });

  useEffect(() => {
    if (openTrigger && ready) {
      open();
    }
  }, [openTrigger, open, ready]);

  return null;
}

export default function DashboardPage() {
  const {
    accounts,
    summary,
    stats,
    transactions,
    transactionsPage,
    transactionsAccountFilter,
    transactionsPageSize,
    isLoading,
    error,
    setTransactionsPage,
    setTransactionsAccountFilter,
    setTransactionsPageSize,
    setError,
    setIsLoading,
    refreshAll,
  } = useDashboardData();
  const [linkToken, setLinkToken] = useState<string | null>(null);
  const [shouldOpenLink, setShouldOpenLink] = useState(false);
  const [linkLoading, setLinkLoading] = useState(false);
  const [syncMessage, setSyncMessage] = useState<{
    text: string;
    tone: "info" | "success";
  } | null>(null);
  const syncMessageTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(
    null
  );

  const showSyncMessage = useCallback(
    (text: string, tone: "info" | "success") => {
      if (syncMessageTimeoutRef.current) {
        clearTimeout(syncMessageTimeoutRef.current);
        syncMessageTimeoutRef.current = null;
      }
      setSyncMessage({ text, tone });
      if (tone === "success") {
        syncMessageTimeoutRef.current = setTimeout(() => {
          setSyncMessage(null);
          syncMessageTimeoutRef.current = null;
        }, 3000);
    }
    },
    []
  );

  useEffect(() => {
    return () => {
      if (syncMessageTimeoutRef.current) {
        clearTimeout(syncMessageTimeoutRef.current);
      }
    };
  }, []);

  const fallbackTotalBalance = useMemo(
    () =>
      accounts.reduce(
        (sum, account) => sum + (toNumber(account.balance_current) ?? 0),
        0
      ),
    [accounts]
  );
  const fallbackAvailableBalance = useMemo(
    () =>
      accounts.reduce(
        (sum, account) => sum + (toNumber(account.balance_available) ?? 0),
        0
      ),
    [accounts]
  );
  const availableBalance =
    summary?.total_balance_available ?? fallbackAvailableBalance ?? 0;
  const totalBalance =
    summary?.total_balance_current ?? fallbackTotalBalance ?? availableBalance;
  const accountCount = summary?.account_count ?? accounts.length;
  const primaryCurrency =
    summary?.primary_currency ?? accounts[0]?.currency ?? "GBP";
  const monthlyInflow =
    toNumber(summary?.monthly_inflow) ??
    toNumber(stats?.summary?.monthly_inflow) ??
    0;
  const monthlyOutflow =
    toNumber(summary?.monthly_outflow) ??
    toNumber(stats?.summary?.monthly_outflow) ??
    0;
  const runwayDays = stats?.analytics?.runway_days ?? null;
  const lastUpdated =
    summary?.last_synced_at ??
    summary?.as_of ??
    stats?.summary?.last_synced_at ??
    stats?.summary?.as_of ??
    null;

  const analyticsDailyCashflow = stats?.analytics?.daily_cashflow ?? [];
  const analyticsWeeklyCashflow = stats?.analytics?.weekly_cashflow ?? [];
  const analyticsMonthlyCashflow = stats?.analytics?.monthly_cashflow ?? [];
  const analyticsRunwayProjection = stats?.analytics?.runway_projection ?? [];
  const analyticsAverageDailyBurn = stats?.analytics?.average_daily_burn ?? 0;
  const analyticsNetOutflow90 = stats?.analytics?.net_outflow_90 ?? 0;

  const handleCreateLinkToken = useCallback(async () => {
    setLinkLoading(true);
    setError(null);
    try {
      const response = await apiFetch<{ link_token: string }>(
        "/api/plaid/link_token/create",
        {
          method: "POST",
          body: JSON.stringify({}),
        }
      );
      setLinkToken(response.link_token);
      setShouldOpenLink(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to start Plaid Link"
      );
    } finally {
      setLinkLoading(false);
    }
  }, []);

  const handlePlaidSuccess = useCallback<PlaidLinkOnSuccess>(
    async (publicToken) => {
      try {
        showSyncMessage("Sync in progress…", "info");
        await apiFetch("/api/plaid/exchange", {
          method: "POST",
          body: JSON.stringify({ public_token: publicToken }),
        });
        setShouldOpenLink(false);
        setLinkToken(null);
        await refreshAll();
        showSyncMessage("Sync complete", "success");
      } catch (err) {
        setSyncMessage(null);
        setError(
          err instanceof Error ? err.message : "Failed to exchange Plaid token"
        );
      }
    },
    [refreshAll, showSyncMessage]
  );

  const handlePlaidExit = useCallback<PlaidLinkOnExit>(
    (_error: PlaidLinkError | null, _metadata: PlaidLinkOnExitMetadata) => {
      setShouldOpenLink(false);
    },
    []
  );

  const handleRefreshClick = useCallback(() => {
    setIsLoading(true);
    showSyncMessage("Sync in progress…", "info");
    apiFetch("/api/sync", { method: "POST" })
      .then(() => refreshAll())
      .then(() => showSyncMessage("Sync complete", "success"))
      .catch((err) => {
        setSyncMessage(null);
        setError(err instanceof Error ? err.message : "Failed to refresh data");
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, [refreshAll, showSyncMessage]);

  const cashZeroDate = useMemo(() => {
    if (!runwayDays || !Number.isFinite(runwayDays)) {
      return null;
    }
    const target = new Date();
    target.setDate(target.getDate() + Math.round(runwayDays));
    return target.toLocaleDateString("en-GB", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  }, [runwayDays]);

  const userDisplayName = DEFAULT_USER.replace(/[_\-]/g, " ");
  const avatarLabel = DEFAULT_USER.slice(0, 2).toUpperCase();

  return (
    <>
      <div className="min-h-screen bg-white">
        <Sidebar avatarLabel={avatarLabel} userDisplayName={userDisplayName} />

        <main className="ml-64 flex flex-col gap-7 px-8 py-10 md:px-12">
          <HeaderBar
            title="Accounts"
            subtitle="Add or manage your linked bank accounts"
            onRefresh={handleRefreshClick}
            onLinkAccount={handleCreateLinkToken}
            isRefreshing={isLoading}
            isLinking={linkLoading}
          />

          {error && accounts.length > 0 && (
            <div className="rounded-3xl bg-rose-100/70 px-5 py-4 text-sm font-semibold text-rose-700">
              {error}
            </div>
          )}

          {syncMessage && (
            <div
              className={`rounded-3xl px-5 py-4 text-sm font-semibold ${
                syncMessage.tone === "success"
                  ? "bg-emerald-100/70 text-emerald-700"
                  : "bg-primary/10 text-primary"
              }`}
            >
              {syncMessage.text}
            </div>
          )}

          {accounts.length === 0 ? (
            <div className="rounded-3xl border border-dashed border-primary/40 bg-primary/5 px-8 py-12 text-center">
              <div className="text-lg font-semibold text-primary">
                Connect your first bank to see aggregated balances and activity.
              </div>
              <p className="mt-2 text-sm text-primary/70">
                Once linked, we’ll populate balances, cash runway, and recent
                transactions automatically.
              </p>
              <button
                type="button"
                onClick={handleCreateLinkToken}
                className="mt-6 inline-flex items-center justify-center rounded-full bg-primary px-6 py-2 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(33,25,184,0.25)] transition hover:-translate-y-0.5 hover:shadow-[0_18px_36px_rgba(33,25,184,0.32)]"
              >
                + Link bank account
              </button>
            </div>
          ) : (
            <>
              <SummaryCards
                totalBalance={totalBalance}
                availableBalance={availableBalance}
                accountCount={accountCount}
                monthlyInflow={monthlyInflow}
                monthlyOutflow={monthlyOutflow}
                primaryCurrency={primaryCurrency}
                lastUpdated={lastUpdated}
              />

              <AccountsGrid
                accounts={accounts}
                onLinkAccount={handleCreateLinkToken}
              />

              <AnalyticsSection
                runwayDays={runwayDays}
                cashZeroDate={cashZeroDate}
                primaryCurrency={primaryCurrency}
                averageDailyBurn={analyticsAverageDailyBurn}
                netOutflow90={analyticsNetOutflow90}
                dailyCashflow={analyticsDailyCashflow}
                weeklyCashflow={analyticsWeeklyCashflow}
                monthlyCashflow={analyticsMonthlyCashflow}
                runwayProjection={analyticsRunwayProjection}
              />

              <TransactionsTable
                transactions={transactions}
                accounts={accounts}
                onPageChange={(newPage) => {
                  setTransactionsPage(newPage);
                }}
                onAccountFilterChange={(accountId) => {
                  setTransactionsAccountFilter(accountId);
                  setTransactionsPage(1);
                }}
                onPageSizeChange={(size) => {
                  setTransactionsPageSize(size);
                  setTransactionsPage(1);
                }}
                defaultPageSize={transactionsPageSize}
              />
            </>
          )}
        </main>
      </div>

      {linkToken && (
        <PlaidLinkHandler
          linkToken={linkToken}
          openTrigger={shouldOpenLink}
          onSuccess={handlePlaidSuccess}
          onExit={handlePlaidExit}
        />
      )}
    </>
  );
}
