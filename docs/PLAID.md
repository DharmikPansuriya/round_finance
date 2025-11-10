# Plaid Integration Guide

This doc explains how Plaid fits into the project: config, token flow, sync jobs, and how to hook up webhooks later.

## 1. Environment Configuration

Set these vars in `.env` or your secrets store:

| Variable               | Description                                                |
| ---------------------- | ---------------------------------------------------------- |
| `PLAID_CLIENT_ID`      | Plaid client ID (sandbox or prod)                          |
| `PLAID_SECRET`         | Plaid secret for the chosen env                            |
| `PLAID_ENV`            | `sandbox`, `development`, `production` (default `sandbox`) |
| `PLAID_COUNTRY_CODES`  | Comma-separated list, e.g. `GB,US`                         |
| `PLAID_PRODUCTS`       | Comma-separated list, default `transactions`               |
| `PLAID_WEBHOOK_URL`    | HTTPS endpoint Plaid triggers (optional)                   |
| `PLAID_REDIRECT_URI`   | OAuth redirect for certain banks (optional)                |
| `PLAID_ENCRYPTION_KEY` | 32-byte base64 key for encrypting tokens                   |

> Generate `PLAID_ENCRYPTION_KEY` once using:
>
> ```bash
> python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
> ```

If `PLAID_CLIENT_ID` and `PLAID_SECRET` are blank, the backend refuses to instantiate the Plaid provider (`is_plaid_enabled()` will be `False`).

## 2. Token Flow Overview

1. **Create link token** – Frontend hits `POST /api/plaid/link_token/create`; backend returns `{ link_token }`.
2. **Open Plaid Link** – `PlaidLinkHandler` calls `usePlaidLink` and opens the modal once Plaid is ready.
3. **Exchange public token** – After success, frontend POSTs `/api/plaid/exchange` with `{ public_token }`.
4. **Store credentials** – Backend swaps the public token for `access_token` + `item_id`, saves connection data with encrypted tokens.
5. **Initial sync** – `_sync_connection_data()` pulls balances and transactions, storing the cursor for next time.

## 3. Sync Mechanics

- **Accounts** – `accounts_balance_get` gives us balances; we `update_or_create` each `Account` and set `last_synced_at`.
- **Transactions** – `transactions_sync` returns new/changed transactions plus a `next_cursor`; we upsert `Transaction` rows and store the latest cursor.
- **Auto worker** – `docker-compose` has a `sync` service looping `python manage.py sync_bank --hours 6` every hour.
- **Manual refresh** – `POST /api/sync` runs the same helper and records audit entries.

## 4. Audit Trail & Security

- Audit log stores link start/end plus sync start/success/failure, including counts or errors.
- Access tokens and cursors are encrypted (Fernet) before persisting.
- Default demo user is from `DEFAULT_DEMO_USERNAME`; override via `X-Demo-User` header.

## 5. Webhook Integration (Recommended)

Plaid webhooks allow near real-time updates without polling. To enable:

1. **Add endpoint** – e.g. `POST /api/webhook/plaid`.
2. **Verify signature** – Use Plaid’s verification key (fetch via `plaid.webhook_verification_key.get`).
3. **Run sync** – Lookup `Connection` by `item_id`, call `_sync_connection_data`, and log the webhook event.
4. **Removed transactions** – Handle `TRANSACTIONS_REMOVED` by marking those transactions deleted or archived.
5. **Tell Plaid** – Set `PLAID_WEBHOOK_URL` in env or when creating the link token.

See Plaid docs: [Transactions Webhooks](https://plaid.com/docs/api/products/transactions/#transactions-webhooks).

## 6. Troubleshooting

| Symptom                                | Possible Cause                      | Fix                                                                   |
| -------------------------------------- | ----------------------------------- | --------------------------------------------------------------------- |
| `Plaid credentials are not configured` | `PLAID_CLIENT_ID/SECRET` missing    | Add them to `.env` and restart containers                             |
| `PLAID_ENCRYPTION_KEY` errors          | Key missing or not 32-byte base64   | Regenerate key; keep it unquoted                                      |
| `UNKNOWN_FIELDS` from Plaid            | Payload contains unsupported fields | Only send `cursor` when you actually have one                         |
| Link opens but exchange fails          | Wrong backend URL or secrets        | Check `NEXT_PUBLIC_API_BASE`, Plaid env vars, and browser network log |

## 7. Useful Commands

```bash
# Sync last 6 hours
docker compose run --rm backend python manage.py sync_bank --hours 6

# Full resync (careful)
docker compose run --rm backend python manage.py sync_bank --hours 0

# Inspect audit log
docker compose run --rm backend python manage.py shell
>>> from accounts.models import AuditLog
>>> AuditLog.objects.all()[:5]
```

## 8. Next Steps

- Add a webhook endpoint + signature check.
- Monitor sync failures and send alerts.
- Log more events (unlink, exports, permission changes).
- Rate-limit manual syncs so users don’t hit Plaid limits.
