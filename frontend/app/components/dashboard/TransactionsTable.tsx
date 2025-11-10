import { useEffect, useMemo, useState } from "react";
import { Account, Paginated, Transaction } from "../../types";
import {
  formatCurrency,
  formatDateShort,
  toNumber,
} from "../../utils/formatters";

type TransactionsTableProps = {
  transactions: Paginated<Transaction> | null;
  accounts: Account[];
  onPageChange?: (page: number) => void;
  onAccountFilterChange?: (accountId: string | "all") => void;
  onPageSizeChange?: (pageSize: number) => void;
  defaultPageSize?: number;
};

const formatLabel = (value?: string | null) => {
  if (!value) {
    return null;
  }
  return value
    .toString()
    .split(/[\s_-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
};

const PAGE_SIZE_OPTIONS = [10, 20, 50];

export function TransactionsTable({
  transactions,
  accounts,
  onPageChange,
  onAccountFilterChange,
  onPageSizeChange,
  defaultPageSize = 10,
}: TransactionsTableProps) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(defaultPageSize);
  const [accountFilter, setAccountFilter] = useState<string | "all">("all");

  const transactionsList = transactions?.results ?? [];
  const totalCount = transactions?.count ?? 0;

  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  const accountMap = useMemo(
    () => new Map(accounts.map((account) => [String(account.id), account])),
    [accounts]
  );

  const handlePageChange = (nextPage: number) => {
    const clamped = Math.min(Math.max(nextPage, 1), totalPages);
    if (clamped === page) {
      return;
    }
    setPage(clamped);
    onPageChange?.(clamped);
  };

  const handleAccountFilterChange = (value: string) => {
    setAccountFilter(value);
    setPage(1);
    onAccountFilterChange?.(value);
  };

  const handlePageSizeChange = (size: number) => {
    setPageSize(size);
    setPage(1);
    onPageSizeChange?.(size);
  };

  useEffect(() => {
    setPageSize(defaultPageSize);
  }, [defaultPageSize]);

  return (
    <section className="rounded-3xl bg-white p-7 shadow-soft-xl">
      <div className="flex flex-col gap-4 pb-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-2">
        <h2 className="text-2xl font-semibold text-slate-950">
          Recent transactions
        </h2>
          <p className="text-sm text-slate-500">
            Showing {transactionsList.length} of {totalCount} total
          </p>
        </div>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <label className="flex flex-col text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
            Institution • account
            <select
              value={accountFilter}
              onChange={(event) =>
                handleAccountFilterChange(event.target.value)
              }
              className="mt-1 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-600 outline-none transition focus:border-primary focus:ring focus:ring-primary/20"
            >
              <option value="all">All accounts</option>
              {accounts.map((account) => (
                <option key={account.id} value={String(account.id)}>
                  {account.institution_name
                    ? `${account.institution_name} • ${account.name}`
                    : account.name}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
            Page size
            <select
              value={pageSize}
              onChange={(event) => {
                const size = Number(event.target.value);
                handlePageSizeChange(size);
              }}
              className="mt-1 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-600 outline-none transition focus:border-primary focus:ring focus:ring-primary/20"
            >
              {PAGE_SIZE_OPTIONS.map((sizeOption) => (
                <option key={sizeOption} value={sizeOption}>
                  {sizeOption}
                </option>
              ))}
            </select>
          </label>
      </div>
      </div>

      <div className="mt-4 overflow-hidden rounded-2xl border border-slate-200/60">
        <table className="min-w-full divide-y divide-slate-200/60 text-left text-sm">
          <thead className="bg-[#f5f2ff] text-xs font-semibold uppercase tracking-[0.12em] text-slate-600">
            <tr>
              <th className="px-6 py-3">Date</th>
              <th className="px-6 py-3">To / From</th>
              <th className="px-6 py-3">Amount</th>
              <th className="px-6 py-3">Payment Method</th>
              <th className="px-6 py-3">Bank</th>
              <th className="px-6 py-3">Account</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200/40 bg-white">
            {transactionsList.length === 0 ? (
              <tr>
                <td
                  colSpan={6}
                  className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                >
                  {transactions?.count
                    ? "No transactions match the selected filter."
                    : "Link an account to see transactions."}
                </td>
              </tr>
            ) : (
              transactionsList.map((txn) => {
                const account = accountMap.get(String(txn.account));
                const amount = toNumber(txn.amount) ?? 0;
                const paymentMethod =
                  formatLabel(txn.payment_channel) ??
                  formatLabel(txn.transaction_type) ??
                  "Transfer";

                return (
                  <tr
                    key={txn.id}
                    className="transition hover:bg-primary/5 focus-within:bg-primary/5"
                  >
                    <td className="px-6 py-4">
                      {formatDateShort(txn.posted_at)}
                    </td>
                    <td className="px-6 py-4">
                      {txn.description || (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td
                      className={`px-6 py-4 font-semibold ${
                        amount >= 0 ? "text-emerald-600" : "text-rose-600"
                      }`}
                    >
                      {formatCurrency(txn.amount, txn.currency)}
                    </td>
                    <td className="px-6 py-4 text-slate-600">
                      {paymentMethod}
                    </td>
                    <td className="px-6 py-4">
                      {account?.institution_name || account?.provider || (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {account?.name ?? txn.account_name}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex flex-col gap-3 text-sm text-slate-600 sm:flex-row sm:items-center sm:justify-between">
        <span>
          Viewing page {page} of {totalPages}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => handlePageChange(page - 1)}
            disabled={page <= 1}
            className="rounded-full border border-slate-200 px-4 py-1 font-medium text-slate-600 transition hover:border-primary hover:text-primary disabled:cursor-not-allowed disabled:opacity-40"
          >
            Previous
          </button>
          <button
            type="button"
            onClick={() => handlePageChange(page + 1)}
            disabled={page >= totalPages}
            className="rounded-full border border-slate-200 px-4 py-1 font-medium text-slate-600 transition hover:border-primary hover:text-primary disabled:cursor-not-allowed disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </section>
  );
}
