# Deployment & Operations Guide

This project ships with Docker for local development and can be deployed to any environment that supports Docker or provides Python/Node runtimes. Below is a checklist covering configuration, services, and operational tasks.

## Environment Variables

Copy `.env.example` into `.env` and set the following at minimum:

| Variable                                       | Description                                                        |
| ---------------------------------------------- | ------------------------------------------------------------------ |
| `DJANGO_SECRET_KEY`                            | Secret key for Django (use a long random string)                   |
| `PLAID_CLIENT_ID`, `PLAID_SECRET`, `PLAID_ENV` | Plaid credentials                                                  |
| `PLAID_ENCRYPTION_KEY`                         | 32-byte base64 key for encrypting Plaid tokens                     |
| `DATABASE_URL` or individual DB vars           | PostgreSQL connection info                                         |
| `DEFAULT_DEMO_USERNAME`                        | Optional default username for demo requests                        |
| `NEXT_PUBLIC_API_BASE`                         | Base URL the frontend should call (e.g. `https://api.example.com`) |

Make sure production secrets are stored securely (e.g. platform secret manager).

## Services

### Backend (Django)

- Runs via `gunicorn core.wsgi:application -b 0.0.0.0:8000 -w <workers>`.
- Requires access to PostgreSQL and Plaid credentials.
- Ensure static files are collected if serving assets (not needed for API-only).

### Frontend (Next.js)

- Can be built with `npm run build` and served via `npm run start` or hosted on Vercel/Netlify.
- Needs `NEXT_PUBLIC_API_BASE` pointing to the backend URL.

### Database (PostgreSQL)

- Production DB should enable SSL, backups, and monitoring.
- Run `python manage.py migrate` on each deploy.

### Sync Worker

- Local docker-compose runs `python manage.py sync_bank --hours 6` every hour.
- In production, run an equivalent Cron/Celery task.
  - Kubernetes CronJob, Heroku Scheduler, AWS EventBridge, etc.
  - Tune frequency based on business needs (e.g. every 1–6 hours).

### Plaid Webhooks (optional but recommended)

- Expose `POST /api/webhook/plaid` (not yet implemented—see docs/PLAID.md for steps).
- Configure the URL in the Plaid dashboard or via link-token creation.
- Make sure the endpoint is publicly reachable over HTTPS.

## Deployment Steps (Docker)

1. Build images:
   ```bash
   docker compose build
   ```
2. Run migrations:
   ```bash
   docker compose run --rm backend python manage.py migrate
   ```
3. (Optional) create admin/demo user:
   ```bash
   docker compose run --rm backend python manage.py create_full_user ...
   ```
4. Start services:
   ```bash
   docker compose up -d
   ```
5. Verify:
   - `curl https://api.example.com/api/summary`
   - Visit frontend URL and confirm data loads.

## Deployment Steps (Managed Platforms)

- **Backend (Render/Fly/Heroku)**

  - Deploy via Dockerfile or buildpack.
  - Set environment variables in the platform dashboard.
  - Provision managed Postgres.
  - Run migrations on release.
  - Configure TLS and domain.

- **Frontend (Vercel/Netlify)**

  - Connect repo, set `NEXT_PUBLIC_API_BASE` to backend URL.
  - Enable Next.js build (`npm install && npm run build`).

- **Sync worker**
  - Use a scheduled job to call `python manage.py sync_bank --hours 6`.
  - Ensure job uses same env vars/secrets as backend.

## Monitoring & Logs

- Capture backend logs (gunicorn) and worker logs (sync job).
- Enable Plaid logging to track API usage.
- Consider alerts for:
  - Sync failures (`AuditLog` with `sync_failed`).
  - Elevated Plaid API error rates.
  - Database connection issues.

## Backups & Data Retention

- Use managed PostgreSQL backups or manual pg_dump.
- Define retention policy for transactions/audit logs if needed (e.g. GDPR).

## Security Checklist

- Use HTTPS everywhere (frontend, backend, webhooks).
- Restrict CORS/CSRF origins to allowed domains (`CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`).
- Rotate Plaid secrets periodically.
- Limit manual sync endpoint (`/api/sync`) to authenticated users in production.
- Capture IP/request metadata in audit logs if compliance requires it.

## Troubleshooting

| Issue                    | Possible Cause                              | Fix                                  |
| ------------------------ | ------------------------------------------- | ------------------------------------ |
| Frontend can’t reach API | Wrong `NEXT_PUBLIC_API_BASE`                | Update env var and redeploy          |
| Sync worker stuck        | Plaid credentials missing or access revoked | Check env vars and Plaid dashboard   |
| Plaid rate limiting      | Sync running too often                      | Reduce frequency or stagger jobs     |
| Database errors          | Missing migrations or connection string     | Run migrations, check `DATABASE_URL` |

## Future Enhancements

- Automate migrations during deployment.
- Integrate observability (Sentry, Datadog) for errors and performance.
- Implement role-based access control and replace demo auth.
