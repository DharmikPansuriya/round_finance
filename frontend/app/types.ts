export type Account = {
  id: string;
  name: string;
  currency: string;
  account_mask?: string;
  balance_available: number | string | null;
  balance_current: number | string | null;
  last_synced_at: string | null;
  institution_name?: string;
  provider?: string;
};

export type Transaction = {
  id: string;
  user_id: string;
  account: string;
  account_name: string;
  provider_tx_id: string;
  posted_at: string;
  description: string;
  amount: number | string;
  currency: string;
  category: string;
  payment_channel?: string;
  transaction_type?: string;
};

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type Summary = {
  as_of: string;
  primary_currency: string;
  total_balance_available: number;
  total_balance_current: number;
  account_count: number;
  monthly_inflow: number;
  monthly_outflow: number;
  last_synced_at: string | null;
};

export type DailyCashflowPoint = {
  date: string;
  inflow: number;
  outflow: number;
  net: number;
};

export type WeeklyCashflowPoint = {
  week_start: string;
  inflow: number;
  outflow: number;
  net: number;
};

export type MonthlyCashflowPoint = {
  month_start: string;
  inflow: number;
  outflow: number;
  net: number;
};

export type RunwayProjectionPoint = {
  date: string;
  projected_cash: number;
  primary_currency: string;
};

export type StatsResponse = {
  summary: Summary;
  analytics: {
    runway_days: number | null;
    average_daily_burn: number;
    net_outflow_90: number;
    daily_cashflow: DailyCashflowPoint[];
    weekly_cashflow: WeeklyCashflowPoint[];
    monthly_cashflow: MonthlyCashflowPoint[];
    runway_projection: RunwayProjectionPoint[];
  };
};
