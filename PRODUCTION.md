# Konesans Arena Production

## Frontend: Vercel

1. Deploy the `frontend/` folder on Vercel.
2. Set environment variables:
   - `NEXT_PUBLIC_API_BASE_URL=https://<api-domain>/api`
   - `NEXT_PUBLIC_DJANGO_BASE_URL=https://<api-domain>`
3. Add the final domain after DNS is ready.

## Backend: Render/Railway

1. Create PostgreSQL.
2. Deploy the Django API with `render.yaml` or equivalent Railway settings.
3. Set environment variables from `.env.example`.
4. Run migrations and collect static during deploy.
5. Keep `DEBUG=False`.
6. Use `STATICFILES_STORAGE_BACKEND=whitenoise.storage.CompressedManifestStaticFilesStorage` after `collectstatic` is wired in production.

## Required Secrets

- `SECRET_KEY`
- `DATABASE_URL`
- `MONCASH_CLIENT_ID`
- `MONCASH_CLIENT_SECRET`
- `PAYMENT_WEBHOOK_SECRET`
- `NATCASH_MERCHANT_ID`
- `NATCASH_API_KEY`
- `OPENAI_API_KEY`
- `SENTRY_DSN`

## Before Launch

- Replace placeholder domains in `render.yaml` and `frontend/vercel.json`.
- Add real MonCash/NatCash credentials and callback URLs.
- Move media uploads to persistent disk or object storage.
- Enable monitoring: Render logs plus Sentry.
- Test: register, login, create match, join, approve, play, result, payment callback.
