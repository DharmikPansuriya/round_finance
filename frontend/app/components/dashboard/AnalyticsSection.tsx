import { useMemo } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { TooltipProps } from "recharts";
import type {
  NameType,
  ValueType,
  Payload,
} from "recharts/types/component/DefaultTooltipContent";

import { formatCurrency, formatRunway } from "../../utils/formatters";
import {
  DailyCashflowPoint,
  MonthlyCashflowPoint,
  RunwayProjectionPoint,
  WeeklyCashflowPoint,
} from "../../types";

type AnalyticsSectionProps = {
  runwayDays: number | null;
  cashZeroDate: string | null;
  primaryCurrency: string;
  averageDailyBurn: number;
  netOutflow90: number;
  dailyCashflow: DailyCashflowPoint[];
  weeklyCashflow: WeeklyCashflowPoint[];
  monthlyCashflow: MonthlyCashflowPoint[];
  runwayProjection: RunwayProjectionPoint[];
};

const formatShortDate = (value: string) =>
  new Date(value).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
  });

type CurrencyTooltipProps = {
  currency: string;
} & TooltipProps<ValueType, NameType>;

function CurrencyTooltip({
  active,
  payload,
  label,
  currency,
}: CurrencyTooltipProps) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }

  const items = payload as Payload<ValueType, NameType>[];

  return (
    <div className="rounded-lg bg-slate-900/90 px-3 py-2 text-xs text-white shadow-lg">
      <div className="font-semibold">{label}</div>
      <ul className="mt-1 space-y-1">
        {items.map((entry) => (
          <li
            key={entry.name ?? entry.dataKey}
            className="flex items-center justify-between gap-4"
          >
            <span className="capitalize text-white/80">
              {entry.name ?? entry.dataKey}
            </span>
            <span className="font-semibold text-white">
              {formatCurrency(Number(entry.value ?? 0), currency)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function AnalyticsSection({
  runwayDays,
  cashZeroDate,
  primaryCurrency,
  averageDailyBurn,
  netOutflow90,
  dailyCashflow,
  weeklyCashflow,
  monthlyCashflow,
  runwayProjection,
}: AnalyticsSectionProps) {
  const runwayData = useMemo(
    () =>
      runwayProjection.map((point) => ({
        label: new Date(point.date).toLocaleDateString("en-GB", {
          day: "2-digit",
          month: "short",
        }),
        cash: point.projected_cash,
      })),
    [runwayProjection]
  );

  const dailyChartData = useMemo(
    () =>
      dailyCashflow.slice(-14).map((point) => ({
        label: formatShortDate(point.date),
        inflow: point.inflow,
        outflow: -point.outflow,
        net: point.net,
      })),
    [dailyCashflow]
  );

  const monthlyChartData = useMemo(
    () =>
      monthlyCashflow.map((month) => ({
        label: new Date(month.month_start).toLocaleDateString("en-GB", {
          month: "short",
          year: "2-digit",
        }),
        inflow: month.inflow,
        outflow: month.outflow,
        net: month.net,
      })),
    [monthlyCashflow]
  );

  const recentWeek = weeklyCashflow.at(-1);

  const projectedCashZero = useMemo(() => {
    const zeroPoint = runwayProjection.find(
      (point) => point.projected_cash <= 0
    );
    return zeroPoint
      ? new Date(zeroPoint.date).toLocaleDateString("en-GB", {
          day: "2-digit",
          month: "short",
          year: "numeric",
        })
      : null;
  }, [runwayProjection]);

  const displayCashZero = cashZeroDate ?? projectedCashZero;

  return (
    <section className="grid gap-6 lg:grid-cols-3">
      <div className="flex flex-col rounded-3xl border border-slate-200/80 bg-gradient-to-br from-white via-white to-slate-50 p-6 shadow-[0_24px_48px_-28px_rgba(15,23,42,0.35)]">
        <div className="rounded-2xl bg-slate-50 px-4 py-3">
          <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
            Runway overview
          </span>
        </div>

        <div className="mt-4 flex flex-col gap-2">
          <span className="text-3xl font-bold text-slate-950">
          {formatRunway(runwayDays)}
          </span>
          <span className="text-sm font-medium text-slate-600">
            Cash zero{" "}
            {displayCashZero ? `expected ${displayCashZero}` : "not projected"}
          </span>
        </div>

        <div className="mt-6 h-40">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={runwayData}
              margin={{ top: 10, right: 0, left: -20, bottom: 0 }}
            >
              <defs>
                <linearGradient id="runwayGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 11, fill: "#475569" }}
                interval="preserveStartEnd"
              />
              <YAxis hide domain={["dataMin", "dataMax"]} />
              <Tooltip
                content={<CurrencyTooltip currency={primaryCurrency} />}
              />
              <Area
                type="monotone"
                dataKey="cash"
                stroke="#6366f1"
                strokeWidth={2}
                fill="url(#runwayGradient)"
                name="Projected cash"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-auto grid grid-cols-2 gap-4 text-sm">
          <div className="rounded-2xl bg-white/95 p-4 shadow-sm">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
              Avg daily burn
            </div>
            <div className="mt-2 text-lg font-semibold text-slate-900">
              {formatCurrency(averageDailyBurn, primaryCurrency)}
            </div>
          </div>
          <div className="rounded-2xl bg-white/95 p-4 shadow-sm">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
              Net outflow (90d)
            </div>
            <div className="mt-2 text-lg font-semibold text-slate-900">
              {formatCurrency(netOutflow90, primaryCurrency)}
            </div>
          </div>
        </div>
      </div>

      <div className="flex flex-col rounded-3xl border border-slate-200/80 bg-white p-6 shadow-[0_24px_48px_-28px_rgba(15,23,42,0.35)]">
        <div className="rounded-2xl bg-slate-50 px-4 py-3">
          <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
            Daily cashflow
          </span>
        </div>

        <div className="mt-4 flex items-start justify-between gap-4">
          <div>
            <p className="text-sm text-slate-600">
              {dailyChartData.length > 0
                ? `${dailyChartData[0].label} – ${
                    dailyChartData[dailyChartData.length - 1].label
                  }`
                : "No activity"}
            </p>
          </div>
          <div className="flex gap-3 text-xs text-slate-500">
            <div className="text-right">
              <div>Inflow</div>
              <div className="text-sm font-semibold text-emerald-600">
                {formatCurrency(
                  dailyChartData.reduce(
                    (sum, entry) => sum + (entry.inflow ?? 0),
                    0
                  ),
                  primaryCurrency
                )}
              </div>
            </div>
            <div className="text-right">
              <div>Outflow</div>
              <div className="text-sm font-semibold text-rose-600">
                {formatCurrency(
                  dailyChartData.reduce(
                    (sum, entry) => sum + Math.abs(entry.outflow ?? 0),
                    0
                  ),
                  primaryCurrency
                )}
              </div>
            </div>
            <div className="text-right">
              <div>Net</div>
              <div className="text-sm font-semibold text-slate-900">
                {formatCurrency(
                  dailyChartData.reduce((sum, entry) => sum + entry.net, 0),
                  primaryCurrency
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6 flex-1">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={dailyChartData}
              margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 11, fill: "#475569" }}
                interval="preserveStartEnd"
              />
              <YAxis hide />
              <Tooltip
                content={<CurrencyTooltip currency={primaryCurrency} />}
              />
              <Bar
                dataKey="inflow"
                name="Inflow"
                fill="#22c55e"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="outflow"
                name="Outflow"
                fill="#f97316"
                radius={[0, 0, 4, 4]}
              />
              <Bar
                dataKey="net"
                name="Net"
                fill="#6366f1"
                radius={4}
                opacity={0.5}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="flex flex-col rounded-3xl border border-slate-200/80 bg-white p-6 shadow-[0_24px_48px_-28px_rgba(15,23,42,0.35)]">
        <div className="rounded-2xl bg-slate-50 px-4 py-3">
          <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
            Monthly & weekly trend
          </span>
        </div>

        <div className="mt-4 h-52">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={monthlyChartData}
              margin={{ top: 10, right: 0, left: -20, bottom: 0 }}
            >
              <defs>
                <linearGradient
                  id="monthlyGradient"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#475569" }} />
              <YAxis hide />
              <Tooltip
                content={<CurrencyTooltip currency={primaryCurrency} />}
              />
              <Area
                type="monotone"
                dataKey="net"
                stroke="#6366f1"
                strokeWidth={2}
                fill="url(#monthlyGradient)"
                name="Net"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-auto rounded-2xl bg-slate-50 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
            Latest week snapshot
          </h4>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm text-slate-600">
            <div>
              <dt className="text-xs uppercase tracking-[0.14em] text-slate-400">
                Period
              </dt>
              <dd className="mt-1 font-semibold text-slate-900">
                {recentWeek
                  ? new Date(recentWeek.week_start).toLocaleDateString(
                      "en-GB",
                      {
                        day: "2-digit",
                        month: "short",
                        year: "numeric",
                      }
                    )
                  : "—"}
              </dd>
      </div>
            <div>
              <dt className="text-xs uppercase tracking-[0.14em] text-slate-400">
                Net cashflow
              </dt>
              <dd
                className={`mt-1 font-semibold ${
                  recentWeek && recentWeek.net >= 0
                    ? "text-emerald-600"
                    : "text-rose-600"
                }`}
              >
                {recentWeek
                  ? formatCurrency(recentWeek.net, primaryCurrency)
                  : "—"}
              </dd>
            </div>
          </dl>
          </div>
      </div>
    </section>
  );
}
