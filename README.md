# Round Finance Platform

Finance dashboard with a Django REST backend, Plaid for bank data, and a Next.js frontend. Everything runs in Docker with background syncing, analytics, and basic audit logs.

## Repository Layout

```
.
├── backend/                  # Django project (core) + accounts app
├── frontend/                 # Next.js 14 dashboard (App Router)
├── Dockerfile.backend        # Backend image definition
├── Dockerfile.frontend       # Frontend image definition
├── docker-compose.yml        # Orchestration (db, backend, frontend, sync worker)
├── .env.example              # Sample environment configuration
├── README.md                 # You are here
└── docs/
    ├── PLAID.md            # Plaid integration notes
    ├── DATA_MODEL.md       # Database schema overview
    ├── API.md              # Endpoint reference
    └── DEPLOYMENT.md       # Deploying the stack
```

## Prerequisites

- Docker Desktop (Compose v2)
- Node.js 18+ (if you want to run Next.js outside Docker)
- Python 3.11+ (for running management commands locally)
- Plaid sandbox credentials (optional but needed for real data)

## Quick Start

1. **Copy environment template**

   ```bash
   cp .env.example .env
   ```

   Key values:

   - `PLAID_CLIENT_ID`, `PLAID_SECRET`, `PLAID_ENV` (default `sandbox`)
   - `PLAID_ENCRYPTION_KEY` – generate once with:

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   Optional: `PLAID_WEBHOOK_URL`, `PLAID_REDIRECT_URI`, `PLAID_PRODUCTS`, `PLAID_COUNTRY_CODES`, `DEFAULT_DEMO_USERNAME`, `NEXT_PUBLIC_API_BASE`.

2. **Build containers**

   ```bash
   docker compose build
   ```

3. **Apply migrations**

   ```bash
   docker compose run --rm backend python manage.py migrate
   ```

4. **(Optional) create an admin/demo user**

   ```bash
   docker compose run --rm backend python manage.py create_full_user \
     --username demo --email demo@example.com --password 'demo123@' --staff --superuser
   ```

5. **Launch the stack**

   ```bash
   docker compose up
   ```

   - Dashboard: `http://localhost:3000`
   - Backend API: `http://localhost:8000/api/`
   - PostgreSQL: `localhost:5412` (credentials in `.env`)

6. **Link a bank (Plaid sandbox)**

   - Click “Link bank account” in the UI.
   - Complete the Plaid Link flow (use provided sandbox credentials).
   - The frontend exchanges the `public_token`, triggers a sync, and updates balances, transactions, and analytics.

## Screenshots

![Dashboard summary](docs/screenshots/round_summary.png)
![Transactions table](docs/screenshots/round_transactions.png)

## Assumptions & Shortcuts

- Plaid sandbox only; credentials must be set locally. No production auth or OAuth hand-offs.
- Demo authentication uses the `X-Demo-User` header instead of real login. Every header value maps to (or creates) a user.
- FX rates are hard-coded for demo purposes; no live FX feed.
- Sync worker runs hourly via cron-like loop (`--hours 6` lookback). No Plaid webhooks yet.
- Transactions store positive inflow / negative outflow as returned by Plaid. No currency hedging.
- Frontend styles focus on usability, not pixel-perfect match to the mock.
- No automated tests yet—manual testing only.
- Background jobs, logging, and alerts are minimal to keep scope manageable.

### What Could Go Wrong / Exploit Paths

- **Encryption key missing** – Without `PLAID_ENCRYPTION_KEY`, tokens/cursors could be stored in plaintext (currently prevented unless `allow_plaintext=True`).
- **Auth spoofing** – `X-Demo-User` header lets anyone impersonate another demo user; no real auth or rate limit is enforced.
- **Secrets leakage** – Access tokens live in the database; without strict access controls or TLS everywhere, backups/logs could leak secrets.
- **Stale data / rate limits** – Hourly polling only; high-volume users could hit Plaid limits or see outdated balances.
- **Hard-coded FX** – Inaccurate analytics if accounts span multiple currencies.
- **Missing tests/monitoring** – Bugs or sync failures may go unnoticed without automated checks and alerts.
- **No webhook replay strategy** – Lost/delayed Plaid webhooks could create gaps in transaction history.
- **Infrastructure gaps** – No WAF, API quotas, or abuse detection; heavy usage could degrade service or invite DoS.
- **Frontend XSS/CSRF** – Minimal hardening; the app assumes trusted environments and doesn’t implement CSRF tokens or strict CSP headers yet.

## How This Grows Up

- Deploy via Docker to Render/Fly/Heroku (or similar) with managed Postgres and secrets.
- Replace demo auth with a proper identity provider + JWT/2FA.
- Add Plaid webhooks feeding a queue-backed sync service; keep the hourly worker as a backstop.
- Expand audit/compliance coverage, add observability (logs/metrics/traces), and integrate a secrets manager.
- Harden the database (encryption, backups, migrations, multi-region plan).
- Layer on AI-driven insights once reliable data is flowing.

## Backend Highlights (`backend/`)

- **Framework & auth**: Django 4 + DRF, custom user model with UUID primary keys.
- **Accounts app**:
  - `Connection`, `Account`, `Transaction`, `SyncJob`, `AuditLog` models all use UUID IDs.
  - Hard-coded FX rates allow multi-currency balances in a primary currency (GBP by default).
  - Summary and analytics metrics are computed server-side.
- **Provider layer** (`accounts/provider.py`):
  - `is_plaid_enabled()` checks if Plaid credentials exist.
  - `_sync_connection_data()` handles account + transaction refresh logic for every entry point (Plaid link, manual sync, cron job, future webhooks).
  - `transactions_sync` uses Plaid cursors to fetch only new or changed transactions.
- **Audit logging** (`accounts/audit.py`):
  - Logs link start/complete and sync events (started/succeeded/failed) with user and context.
- **REST API** (`accounts/views.py`):
  - `POST /api/plaid/link_token/create`
  - `POST /api/plaid/exchange`
  - `POST /api/sync`
  - `GET /api/accounts`, `GET /api/transactions`
  - `GET /api/summary`, `GET /api/stats`
- **Auto sync worker**: `docker-compose.yml` defines a `sync` service that runs `sync_bank --hours 6` on a loop (hourly). Adjust sleep/interval as needed.
- **Webhook friendly**: shared sync helper makes it easy to add Plaid webhooks (see `docs/PLAID.md`).

## Frontend Highlights (`frontend/`)

- Next.js 14 (App Router) with Tailwind, Recharts, and the new `useDashboardData` hook.
- `app/api/client.ts` keeps fetch calls consistent with shared headers.
- Dashboard pieces:
  - Summary cards focus on available balance, monthly inflow/outflow, primary currency badge, runway days.
  - `AccountsGrid` renders a horizontal card carousel with spendable vs. current balance.
  - `TransactionsTable` offers institution-aware account filter, page size selector, and server-pagination.
  - `AnalyticsSection` renders runway sparkline, daily cashflow bars, and monthly/weekly stats using Recharts.
- Plaid Link flow:
  - `PlaidLinkHandler` wraps `usePlaidLink` and auto-opens when a link token arrives.
  - On success, `/api/plaid/exchange` is called, data refreshes, and sync messages (`Sync in progress…`, `Sync complete`) display.

## Sync & Analytics Pipeline

- Backend returns balances and analytics in GBP (or whatever you pick as the primary currency) using simple FX rates.
- `compute_summary_metrics()` handles the lightweight dashboard summary; `compute_stats_payload()` builds the heavier analytics block.
- Daily cashflow series includes the latest week for charts; weekly/monthly data feed trends and insights.
- Runway is `total_available / average_daily_burn`; if burn rate is zero or negative we treat it as infinite.
- All sync entry points (Plaid link, manual refresh, hourly worker) call `_sync_connection_data()` so behaviour stays consistent.

## Compliance & Operations

- Audit logs capture link start/finish and sync outcomes with timestamp and user.
- Next steps for SOC 2/PSD2 style compliance: expand audit coverage, store request metadata, add monitoring.
- Security basics:
  - Access tokens and cursors encrypted with `PLAID_ENCRYPTION_KEY`.
  - Django security middleware + configurable CORS/CSRF origins.
  - `X-Demo-User` header drives the demo user for local previews.

## Useful Commands

| Action                 | Command                                                                 |
| ---------------------- | ----------------------------------------------------------------------- |
| Build containers       | `docker compose build`                                                  |
| Run migrations         | `docker compose run --rm backend python manage.py migrate`              |
| Create admin/demo user | `docker compose run --rm backend python manage.py create_full_user ...` |
| Run backend tests      | `docker compose run --rm backend pytest`                                |
| Manual sync            | `docker compose run --rm backend python manage.py sync_bank --hours 0`  |
| Open Django shell      | `docker compose run --rm backend python manage.py shell`                |
| Lint frontend          | `docker compose run --rm frontend npm run lint`                         |

## Roadmap Ideas (priority order)

1. **Secure authentication (JWT + 2FA)** – Replace the `X-Demo-User` header with proper signup/login, JWT access/refresh tokens, and optional 2FA (TOTP/SMS) to protect access.
2. **Plaid webhooks for real-time sync** – Listen to Plaid transaction/balance webhooks so the dashboard updates within minutes instead of waiting for the hourly worker.
3. **Dedicated sync service with queue** – Split sync work into its own microservice and push jobs to a durable queue (SQS/PubSub/RabbitMQ) for throughput, retries, and rate-limit handling.
4. **Automated test coverage** – Add pytest suites for backend services and React Testing Library/Playwright tests for critical frontend flows to avoid regressions.
5. **Production-grade logging & monitoring** – Stream structured logs to LogsFire/Datadog, add tracing/metrics, and alert on sync failures or Plaid API errors.
6. **Data encryption & secrets management** – Encrypt sensitive columns (accounts, transactions), enforce TLS, move secrets into a managed vault, and rotate Plaid creds automatically.
7. **Deeper backend audit trails** – Log every sensitive action (link/unlink, settings changes, data exports) with IP, user agent, and request IDs to meet SOC 2/PSD2 expectations.
8. **Data retention & GDPR tooling** – Define retention windows, implement deletion workflows, and provide audit exports on demand.
9. **Role-based access control** – Introduce organisations, roles, and granular permissions for multi-user teams.
10. **Client-configurable reporting currency** – Store a preferred base currency at the org level and convert all balances/analytics using live FX rates.
11. **Responsive & accessible UI** – Improve breakpoints, touch interactions, and accessibility (ARIA labels, keyboard navigation) for tablet/mobile usage.
12. **Performance & caching** – Add Redis caching for expensive analytics, ensure pagination everywhere, and benchmark large accounts/transaction volumes.
13. **Offline/edge sync strategy** – Plan for webhook replay, idempotency tokens, and dead-letter queues so sync jobs are resilient to outages.
14. **Payroll & CRM integrations** – Pull upcoming payroll from HRIS/CRM systems to model cash outflows and risk exposure more accurately.
15. **Revenue provider integrations** – Sync Stripe/PayPal (or other PSPs) for live receivables and unify inflow reporting.
16. **Frontend product analytics** – Instrument key flows (link completion, filters, sync usage) with privacy-friendly tools (PostHog/Plausible) to guide roadmap decisions.
17. **Internationalisation** – Prepare the UI copy and currency formatting for localisation.
18. **Customer feedback loop** – Add in-app “what’s missing?” prompts or Intercom-style messaging so product decisions stay grounded in user pain points.
19. **API versioning & contract tests** – Publish a versioned API with schema validation (OpenAPI) and contract tests so frontend/mobile clients upgrade safely.
20. **Backup & disaster recovery** – Implement automated database backups, restore drills, and (eventually) multi-region failover.
21. **AI-driven insights** – Layer on anomaly detection and proactive nudges (e.g., cashflow warnings, optimisation suggestions) using the structured analytics data already collected.
