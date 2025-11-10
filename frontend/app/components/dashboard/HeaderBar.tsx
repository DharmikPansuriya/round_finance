import { ArrowPathIcon } from "@heroicons/react/24/outline";

type HeaderBarProps = {
  title: string;
  subtitle: string;
  onRefresh: () => void;
  onLinkAccount: () => void;
  isRefreshing: boolean;
  isLinking: boolean;
};

export function HeaderBar({
  title,
  subtitle,
  onRefresh,
  onLinkAccount,
  isRefreshing,
  isLinking,
}: HeaderBarProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-950">
          {title}
        </h1>
        <p className="mt-1 text-sm font-medium text-slate-600">{subtitle}</p>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing}
          aria-label="Refresh"
          className="flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 shadow-[0_8px_16px_rgba(21,20,36,0.08)] transition hover:text-primary disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isRefreshing ? (
            <ArrowPathIcon
              className="h-5 w-5 animate-spin"
              strokeWidth={1.75}
            />
          ) : (
            <ArrowPathIcon className="h-5 w-5" strokeWidth={1.5} />
          )}
        </button>
        <button
          type="button"
          onClick={onLinkAccount}
          disabled={isLinking}
          className="rounded-xl bg-primary px-5 py-2.5 text-sm font-semibold text-white shadow-[0_16px_28px_rgba(33,25,184,0.28)] transition hover:-translate-y-0.5 hover:shadow-[0_20px_34px_rgba(33,25,184,0.32)] disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isLinking ? "Preparing…" : "+ Link bank account"}
        </button>
      </div>
    </header>
  );
}
