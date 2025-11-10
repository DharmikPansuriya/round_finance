export function toNumber(
  value: number | string | null | undefined
): number | null {
  if (value === null || value === undefined) {
    return null;
  }

  const parsed = typeof value === "string" ? Number(value) : value;
  return Number.isNaN(parsed) ? null : parsed;
}

export function formatCurrency(
  value: number | string | null | undefined,
  currency = "GBP"
) {
  const numeric = toNumber(value);
  if (numeric === null) {
    return "—";
  }
  return new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency,
  }).format(numeric);
}

export function formatDateShort(value: string | null | undefined) {
  if (!value) {
    return "—";
  }
  return new Date(value).toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatRelativeTime(value: string | null | undefined) {
  if (!value) {
    return "—";
  }
  const timestamp = new Date(value).getTime();
  if (Number.isNaN(timestamp)) {
    return "—";
  }
  const diff = Date.now() - timestamp;
  const days = Math.floor(diff / (1000 * 60 * 60 * 24));
  if (days <= 0) {
    return "Today";
  }
  if (days === 1) {
    return "1 day ago";
  }
  if (days < 30) {
    return `${days} days ago`;
  }
  const months = Math.floor(days / 30);
  return `${months} month${months === 1 ? "" : "s"} ago`;
}

export function formatRunway(days: number | null): string {
  if (!days || !Number.isFinite(days) || days <= 0) {
    return "No burn";
  }
  const months = Math.floor(days / 30);
  const remaining = Math.round(days % 30);
  if (months === 0) {
    return `${remaining} days`;
  }
  if (remaining === 0) {
    return `${months} month${months === 1 ? "" : "s"}`;
  }
  return `${months} mo ${remaining} d`;
}

export function generateBarHeights(value: number): number[] {
  const base =
    value > 0 ? Math.min(85, Math.max(35, Math.log10(value + 10) * 20)) : 45;
  return Array.from({ length: 6 }, (_, index) =>
    Math.min(92, Math.max(28, base + (index - 2) * 6))
  );
}

export function generateRunwayPoints(days: number | null): number[] {
  const values = days && Number.isFinite(days) ? days : 360;
  return Array.from({ length: 6 }, (_, index) => {
    const ratio = Math.max(0.2, 1 - index / 5);
    return 30 + ratio * 60 + Math.min(0, values - 180) * 0.02;
  });
}
