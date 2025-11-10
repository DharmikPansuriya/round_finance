# API Reference

All endpoints live under `/api/`. Requests must include the `X-Demo-User` header (defaults to `demo` in the frontend) to scope data to a specific demo user.

## Authentication

- Demo mode: supply `X-Demo-User: some_username`. The backend creates/looks up a user with that username automatically.
- In production you would swap this for real auth (JWT/session) but it’s enough for the prototype.

## Plaid Endpoints

### `POST /api/plaid/link_token/create`

Returns a link token used to open Plaid Link.

**Request body**: `{}` (empty JSON object)

**Response**:

```json
{
  "link_token": "link-sandbox-123..."
}
```

### `POST /api/plaid/exchange`

Exchanges a `public_token` from Plaid Link for a long-lived `access_token`, updates/creates the connection, and runs an initial sync.

**Request body**:

```json
{
  "public_token": "public-sandbox-123..."
}
```

**Response**:

```json
{
  "status": "linked",
  "transactions_synced": 42
}
```

## Core Data Endpoints

### `GET /api/accounts`

Returns all accounts for the current user.

**Response** (array of accounts):

```json
[
  {
    "id": "a6f...",
    "name": "Checking Account",
    "institution_name": "Plaid Bank",
    "currency": "GBP",
    "balance_available": 1200.5,
    "balance_current": 1500.0,
    "account_mask": "1234",
    "last_synced_at": "2025-11-09T20:50:49.253409+00:00"
  }
]
```

### `GET /api/transactions`

Paginated list of transactions. Query parameters:

- `page` (default `1`)
- `page_size` (default `50`, max `200`)
- `account_id` (optional)

**Response**:

```json
{
  "count": 658,
  "next": "https://.../api/transactions?page=2&page_size=50",
  "previous": null,
  "results": [
    {
      "id": "7c1...",
      "account": "a6f...",
      "account_name": "Checking Account",
      "posted_at": "2025-10-15T00:00:00+00:00",
      "description": "Grocery Store",
      "amount": -45.6,
      "currency": "GBP",
      "payment_channel": "in_store",
      "transaction_type": "card",
      "category": "Groceries"
    }
  ]
}
```

### `GET /api/summary`

Lightweight metrics for the summary cards.

**Response**:

```json
{
  "as_of": "2025-11-09T22:10:08.247022+00:00",
  "primary_currency": "GBP",
  "total_balance_available": 12760.0,
  "total_balance_current": 69802.06,
  "account_count": 10,
  "monthly_inflow": 37225.32,
  "monthly_outflow": 79420.32,
  "last_synced_at": "2025-11-09T20:50:49.253409+00:00"
}
```

### `GET /api/stats`

Detailed analytics for charts and runway.

**Response** (truncated):

```json
{
  "summary": {
    "as_of": "2025-11-09T22:10:08.247022+00:00",
    "primary_currency": "GBP",
    "total_balance_available": 12760.0,
    "total_balance_current": 69802.06,
    "account_count": 10,
    "monthly_inflow": 37225.32,
    "monthly_outflow": 79420.32,
    "last_synced_at": "2025-11-09T20:50:49.253409+00:00"
  },
  "analytics": {
    "runway_days": 27.21,
    "average_daily_burn": 468.83,
    "net_outflow_90": 42195.0,
    "daily_cashflow": [
      {"date": "2025-10-15", "inflow": 0.0, "outflow": 1378.0, "net": -1378.0}
    ],
    "weekly_cashflow": [...],
    "monthly_cashflow": [...],
    "runway_projection": [...]
  }
}
```

### `POST /api/sync`

Triggers a manual sync for the current user. Returns counts.

**Response**:

```json
{
  "status": "synced",
  "accounts_updated": 10,
  "transactions_updated": 120
}
```

## Error Handling

Errors return JSON with `detail` and an HTTP status code:

```json
{
  "detail": "Plaid credentials are not configured."
}
```

Common codes:

- `400` – Missing data or invalid parameters
- `401/403` – (If auth added later)
- `503` – Plaid not configured or temporary failure
- `500` – Unexpected error during sync
