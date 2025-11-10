import { BanknotesIcon } from "@heroicons/react/24/outline";

type SidebarProps = {
  avatarLabel: string;
  userDisplayName: string;
};

const NAV_ITEMS = [
  { label: "Accounts", icon: <BanknotesIcon />, active: true },
];

export function Sidebar({ avatarLabel, userDisplayName }: SidebarProps) {
  return (
    <aside className="fixed inset-y-0 left-0 flex w-64 flex-col justify-between border-r border-[#e3ddf7] bg-[#f8f5ff] px-8 pb-10 pt-12">
      <div className="space-y-10">
        <div className="flex items-center justify-center gap-3">
          <div className="text-4xl font-bold tracking-tight text-slate-900">
            Round.
          </div>
        </div>

        <nav className="space-y-6 text-sm">
          <div className="space-y-3">
            <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
              Overview
            </span>
            <ul className="space-y-1.5">
              {NAV_ITEMS.map((item) => (
                <li key={item.label}>
                  <button
                    type="button"
                    className={`flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-left font-medium transition duration-200 ${
                      item.active
                        ? "bg-white text-primary shadow-[0_12px_24px_rgba(33,25,184,0.12)]"
                        : "text-slate-600 hover:bg-white hover:text-primary"
                    }`}
                  >
                    <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-base">
                      {item.icon}
                    </span>
                    {item.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </nav>
      </div>
      <div>
        <div className="flex items-center gap-3 rounded-2xl bg-white/70 px-5 py-4 shadow-[0_18px_38px_rgba(33,25,184,0.1)]">
          <div className="grid h-10 w-10 place-items-center rounded-full bg-primary text-sm font-semibold text-white">
            {avatarLabel}
          </div>
          <div className="text-sm font-semibold text-slate-900">
            {userDisplayName
              .split(" ")
              .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
              .join(" ")}
          </div>
        </div>

        <div className="px-5 pt-4 text-xs font-medium text-slate-600">
          © 2025 <br />
          Round Technologies Ltd
        </div>
      </div>
    </aside>
  );
}
