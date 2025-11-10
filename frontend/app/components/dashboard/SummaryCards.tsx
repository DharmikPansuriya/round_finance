import React from "react";
import { BanknotesIcon } from "@heroicons/react/24/outline";
import { formatCurrency, formatRelativeTime } from "../../utils/formatters";

type SummaryCardsProps = {
  totalBalance: number;
  availableBalance: number;
  accountCount: number;
  monthlyInflow: number;
  monthlyOutflow: number;
  primaryCurrency: string;
  lastUpdated: string | null | undefined;
};

export function SummaryCards({
  totalBalance,
  availableBalance,
  accountCount,
  monthlyInflow,
  monthlyOutflow,
  primaryCurrency,
  lastUpdated,
}: SummaryCardsProps) {
  const accountLabel =
    accountCount === 1 ? "account" : `${accountCount} accounts`;

  return (
    <section className="space-y-4">
      <div className="relative max-w-xl overflow-hidden rounded-3xl lg:max-w-2xl">
        <div className="relative rounded-3xl bg-gradient-to-br from-[#4A2AE4]/90 via-[#5B3AEF]/85 to-[#B74CE7]/80 p-5 text-white backdrop-blur-md">
          <div className="pointer-events-none absolute inset-0 opacity-40 mix-blend-screen">
            <div className="absolute -left-16 top-[-60px] h-40 w-40 rounded-full bg-white/40 blur-3xl" />
            <div className="absolute bottom-[-80px] right-[-40px] h-48 w-48 rounded-full bg-white/30 blur-3xl" />
          </div>
          <div className="relative flex flex-col gap-3">
            {/* <div className="inline-flex w-fit items-center gap-3 rounded-full border border-white/30 bg-white/10 px-3 py-1 text-[11px] uppercase tracking-[0.22em] text-white/70">
              <span className="font-bold text-white">{primaryCurrency}</span>
              <span className="font-semibold text-white/60">Base currency</span>
            </div> */}
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/20 text-white shadow-[0_12px_28px_rgba(255,255,255,0.2)]">
                <BanknotesIcon className="h-4 w-4" strokeWidth={1.5} />
              </div>
              <div className="flex flex-col">
                <span className="text-[11px] font-semibold uppercase tracking-[0.22em] text-white/70">
                  Spendable{" "}
                  <span className="font-extrabold text-white">
                    {primaryCurrency}
                  </span>{" "}
                  balance • {accountLabel}
                </span>
                <span className="text-3xl font-bold tracking-tight text-white">
                  {formatCurrency(availableBalance, primaryCurrency)}
                </span>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs font-medium text-white/80">
              <span>
                <span className="text-white/60">Total balance:</span>{" "}
                {formatCurrency(totalBalance, primaryCurrency)}
              </span>
              <span>
                <span className="text-white/60">Monthly inflow:</span>{" "}
                {formatCurrency(monthlyInflow, primaryCurrency)}
              </span>
              <span>
                <span className="text-white/60">Monthly outflow:</span>{" "}
                {formatCurrency(monthlyOutflow, primaryCurrency)}
              </span>
              <span>
                <span className="text-white/60">Last synced:</span>{" "}
                {formatRelativeTime(lastUpdated)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
