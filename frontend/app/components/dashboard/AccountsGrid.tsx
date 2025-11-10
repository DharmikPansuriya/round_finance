import { Account } from "../../types";
import { formatCurrency, formatRelativeTime } from "../../utils/formatters";

type AccountsGridProps = {
  accounts: Account[];
  onLinkAccount: () => void;
};

export function AccountsGrid({ accounts, onLinkAccount }: AccountsGridProps) {
  const sliderItems = accounts;

  return (
    <section className="space-y-4">
      <div className="flex snap-x gap-5 overflow-x-auto pb-3 hide-scrollbar">
        {sliderItems.map((account) => (
          <AccountCard key={account.id} account={account} />
        ))}
        <LinkAccountCTA onClick={onLinkAccount} />
      </div>
    </section>
  );
}

function AccountCard({ account }: { account: Account }) {
  const availableBalance = formatCurrency(
    account.balance_available,
    account.currency
  );
  const currentBalance = formatCurrency(
    account.balance_current,
    account.currency
  );

  return (
    <div className="flex min-w-[280px] max-w-[320px] snap-center flex-col rounded-3xl bg-primary/5 p-6 transition hover:-translate-y-0.5 hover:bg-primary/10">
      <div className="flex items-start gap-4 mb-6">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/10 text-sm font-semibold text-primary">
          {(account.institution_name || account.provider || "A")
            .slice(0, 1)
            .toUpperCase()}
        </div>
        <div className="flex-1">
          <div className="text-sm font-semibold text-slate-900">
            {account.institution_name || account.provider}
          </div>
          <div className="mt-0.5 text-[11px] font-medium text-slate-500">
            {account.account_mask ? ` •••• ${account.account_mask}` : ""} <br />
            {account.name}
          </div>
        </div>
      </div>

      <div className="mt-auto space-y-6">
        <div className="space-y-1">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary/70">
            Spendable {account.currency || "GBP"}
          </div>
          <div className="text-2xl font-bold tracking-tight text-slate-950">
            {availableBalance}
          </div>
          {availableBalance !== currentBalance && (
            <div className="text-[11px] font-medium text-slate-500">
              Current balance {currentBalance}
            </div>
          )}
        </div>

        <div className="text-[11px] font-medium text-slate-500">
          Last synced {formatRelativeTime(account.last_synced_at)}
        </div>
      </div>
    </div>
  );
}

function LinkAccountCTA({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="min-w-[280px] max-w-[320px] snap-center rounded-3xl border border-dashed border-primary/40 bg-primary/5 p-5 text-sm font-semibold text-primary transition hover:bg-primary/10"
    >
      <div className="flex h-full flex-col items-center justify-center gap-2">
        <span className="text-lg">+ Link bank account</span>
        <span className="text-xs font-medium text-primary/80">
          Connect another bank
        </span>
      </div>
    </button>
  );
}
