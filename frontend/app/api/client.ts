const DEFAULT_API_BASE = "/backend";

export const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE && process.env.NEXT_PUBLIC_API_BASE.trim()
    ? process.env.NEXT_PUBLIC_API_BASE
    : DEFAULT_API_BASE
).replace(/\/$/, "");

export const DEFAULT_USER = process.env.NEXT_PUBLIC_DEFAULT_USER ?? "demo";

export async function apiFetch<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Demo-User": DEFAULT_USER,
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed (${response.status})`);
  }

  return (await response.json()) as T;
}
