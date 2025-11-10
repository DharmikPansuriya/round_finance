# Data Model Overview

This doc walks through the main database tables, their relationships, and fields that matter for the dashboard. All models live in `backend/accounts/models.py` unless noted otherwise. Primary keys are UUIDs across the board.

## Diagram

```
User (core.User)
  └─< Connection
         ├─< Account
         │     └─< Transaction
         └─< SyncJob
  └─< AuditLog
```

- `A └─< B` means “A has many B”.
- `core.User` is the Django custom user model defined in `backend/core/models.py`.

## Models

### `core.User`

- UUID primary key.
- Inherits from `AbstractUser`, so it keeps username, email, names, etc.
- No special fields beyond default Django auth fields.

### `Connection`

Represents a Plaid (or mock) item linked to a user.

| Field                     | Type                 | Notes                        |
| ------------------------- | -------------------- | ---------------------------- |
| `id`                      | UUID                 | Primary key                  |
| `user`                    | FK → `core.User`     | Owner of the connection      |
| `provider`                | `CharField`          | `plaid` or `mock`            |
| `item_id`                 | `CharField`          | Plaid item identifier        |
| `access_token`            | `EncryptedTextField` | Stored encrypted with Fernet |
| `cursor`                  | `EncryptedTextField` | Plaid transactions cursor    |
| `institution_id`          | `CharField`          | Plaid institution ID         |
| `institution_name`        | `CharField`          | Display name                 |
| `institution_logo`        | `TextField`          | Base64 logo (if provided)    |
| `institution_url`         | `CharField`          | Institution URL              |
| `status`                  | `CharField`          | `active`, `inactive`, etc.   |
| `last_synced_at`          | `DateTimeField`      | Last successful sync         |
| `created_at`/`updated_at` | Timestamps           | Auto-managed                 |

### `Account`

Bank account synced for a given connection.

| Field                     | Type              | Notes                                          |
| ------------------------- | ----------------- | ---------------------------------------------- |
| `id`                      | UUID              | Primary key                                    |
| `connection`              | FK → `Connection` | Parent connection                              |
| `user`                    | FK → `core.User`  | Cached for convenience                         |
| `provider_account_id`     | `CharField`       | Plaid account ID                               |
| `name`                    | `CharField`       | Account display name                           |
| `type`                    | `CharField`       | High-level type (`depository`, `credit`, etc.) |
| `currency`                | `CharField`       | ISO code (e.g. `GBP`)                          |
| `balance_available`       | `DecimalField`    | Spendable balance                              |
| `balance_current`         | `DecimalField`    | Current balance                                |
| `account_mask`            | `CharField`       | Last 2–4 digits                                |
| `last_synced_at`          | `DateTimeField`   | Last balance refresh                           |
| `created_at`/`updated_at` | Timestamps        | Auto-managed                                   |

**Relationships**

- Unique constraint on `(connection, provider_account_id)`.
- Indexed by user and connection for quick lookups.

### `Transaction`

Individual transactions tied to an account.

| Field                     | Type             | Notes                              |
| ------------------------- | ---------------- | ---------------------------------- |
| `id`                      | UUID             | Primary key                        |
| `user`                    | FK → `core.User` | Owner (denormalised for queries)   |
| `account`                 | FK → `Account`   | Account that owns the txn          |
| `provider_tx_id`          | `CharField`      | Plaid transaction ID               |
| `posted_at`               | `DateTimeField`  | Transaction date/time              |
| `description`             | `TextField`      | Merchant/payee info                |
| `payment_channel`         | `CharField`      | `in_store`, `online`, `atm`, etc.  |
| `transaction_type`        | `CharField`      | Additional type info               |
| `amount`                  | `DecimalField`   | Positive inflow / negative outflow |
| `currency`                | `CharField`      | ISO code                           |
| `category`                | `CharField`      | Plaid category string              |
| `created_at`/`updated_at` | Timestamps       | Auto-managed                       |

**Indexes / Constraints**

- Unique on `(account, provider_tx_id)` to prevent duplicates.
- Indexed by `user` and `posted_at` for analytics.

### `SyncJob`

Tracks manual or automated sync runs.

| Field         | Type              | Notes                                  |
| ------------- | ----------------- | -------------------------------------- |
| `id`          | UUID              | Primary key                            |
| `user`        | FK → `core.User`  | User associated with the job           |
| `connection`  | FK → `Connection` | Connection being synced                |
| `started_at`  | `DateTimeField`   | When the sync started                  |
| `finished_at` | `DateTimeField`   | When it ended (nullable while running) |
| `status`      | `CharField`       | `pending`, `success`, `failed`         |
| `error`       | `TextField`       | Error details if failed                |
| `created_at`  | `DateTimeField`   | Auto timestamp                         |

**Helpers**

- `mark_success()` and `mark_failed()` update status and timestamps.

### `AuditLog`

Stores audit events for compliance purposes.

| Field        | Type             | Notes                                                                                       |
| ------------ | ---------------- | ------------------------------------------------------------------------------------------- |
| `id`         | UUID             | Primary key                                                                                 |
| `user`       | FK → `core.User` | Optional (can be null if user missing)                                                      |
| `action`     | `CharField`      | One of: `link_initiated`, `link_completed`, `sync_started`, `sync_succeeded`, `sync_failed` |
| `context`    | `JSONField`      | Arbitrary payload with details                                                              |
| `created_at` | `DateTimeField`  | Auto timestamp                                                                              |

**Indexes**

- Indexed by action, created_at, and user+created_at for filtering/searching.

## Data Flow Summary

1. User launches Plaid Link → `Connection` is created/updated.
2. `_sync_connection_data` runs:
   - Pulls balances → updates `Account` rows.
   - Runs `transactions_sync` → upserts `Transaction` rows, stores cursor on `Connection`.
3. Sync stats logged in `AuditLog` and optionally `SyncJob` (if cron/command).
4. Frontend fetches summary/analytics APIs which aggregate from `Account` and `Transaction` data.
