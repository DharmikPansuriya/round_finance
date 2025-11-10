import { useCallback, useEffect, useState } from "react";

import {
  Account,
  Paginated,
  StatsResponse,
  Summary,
  Transaction,
} from "../types";
import { apiFetch } from "../api/client";

export type DashboardDataState = {
  accounts: Account[];
  summary: Summary | null;
  stats: StatsResponse | null;
  transactions: Paginated<Transaction> | null;
  transactionsPage: number;
  transactionsAccountFilter: string | "all";
  transactionsPageSize: number;
  isLoading: boolean;
  error: string | null;
  setTransactionsPage: (page: number) => void;
  setTransactionsAccountFilter: (accountId: string | "all") => void;
  setTransactionsPageSize: (size: number) => void;
  setError: (message: string | null) => void;
  setIsLoading: (value: boolean) => void;
  refreshAll: () => Promise<void>;
  fetchTransactions: (
    page?: number,
    accountId?: string | "all",
    pageSize?: number
  ) => Promise<void>;
};

export function useDashboardData(defaultPageSize = 10): DashboardDataState {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [transactions, setTransactions] =
    useState<Paginated<Transaction> | null>(null);
  const [transactionsPage, setTransactionsPage] = useState(1);
  const [transactionsAccountFilter, setTransactionsAccountFilter] = useState<
    string | "all"
  >("all");
  const [transactionsPageSize, setTransactionsPageSize] =
    useState(defaultPageSize);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAccounts = useCallback(async () => {
    const data = await apiFetch<unknown>("/api/accounts");
    if (Array.isArray(data)) {
      setAccounts(data as Account[]);
    } else if (
      data &&
      typeof data === "object" &&
      Array.isArray((data as any).results)
    ) {
      setAccounts((data as any).results as Account[]);
    } else {
      setAccounts([]);
    }
  }, []);

  const fetchSummary = useCallback(async () => {
    const data = await apiFetch<Summary>("/api/summary");
    setSummary(data);
  }, []);

  const fetchStats = useCallback(async () => {
    const data = await apiFetch<StatsResponse>("/api/stats");
    setStats(data);
  }, []);

  const fetchTransactions = useCallback<
    DashboardDataState["fetchTransactions"]
  >(
    async (
      page = transactionsPage,
      accountId = transactionsAccountFilter,
      pageSize = transactionsPageSize
    ) => {
      const params = new URLSearchParams();
      params.set("page", String(page));
      params.set("page_size", String(pageSize));
      if (accountId !== "all") {
        params.set("account_id", accountId);
      }

      const data = await apiFetch<Paginated<Transaction>>(
        `/api/transactions?${params.toString()}`
      );
      setTransactions(data);
    },
    [transactionsPage, transactionsAccountFilter, transactionsPageSize]
  );

  const fetchCoreData = useCallback(async () => {
    await Promise.all([fetchAccounts(), fetchSummary(), fetchStats()]);
    setTransactionsPage(1);
    setTransactionsAccountFilter("all");
    setTransactionsPageSize(defaultPageSize);
  }, [defaultPageSize, fetchAccounts, fetchSummary, fetchStats]);

  const refreshAll = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      await fetchCoreData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to refresh dashboard data"
      );
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [fetchCoreData]);

  const loadAllData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      await fetchCoreData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setIsLoading(false);
    }
  }, [fetchCoreData]);

  useEffect(() => {
    void loadAllData();
  }, [loadAllData]);

  useEffect(() => {
    void fetchTransactions(
      transactionsPage,
      transactionsAccountFilter,
      transactionsPageSize
    );
  }, [
    fetchTransactions,
    transactionsPage,
    transactionsAccountFilter,
    transactionsPageSize,
  ]);

  return {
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
    fetchTransactions,
  };
}
