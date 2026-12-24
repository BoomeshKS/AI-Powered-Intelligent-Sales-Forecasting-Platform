# Configuration and deployment

[Project home](../README.md) · [Workspace guide](WORKSPACE.md) · [Verification results](VERIFICATION.md)

Run commands from the repository root. Keep backend settings in `backend/.env` using [backend/.env.example](../backend/.env.example) as a template, and public frontend settings in `frontend/.env` using [frontend/.env.example](../frontend/.env.example).

## Persistence and accounts

SQLite defaults to `backend/salesgenie.db`. Select an existing database by setting `DATABASE_URL` in `backend/.env`. Run from the repository root so relative paths resolve consistently. The app migrates at startup. The explicit migration command is useful before releasing a new version.

For PostgreSQL set `DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@HOST:5432/DATABASE` and run the same migration command. New records are assigned to the signed-in owner. Legacy rows retain their IDs under a disabled account named `legacy@invalid.local`. Grant an operator access to that workspace by creating a manager with the membership CLI. Registration always provisions a salesperson.

```powershell
.\.venv\Scripts\python -m backend.provision manager@example.com --name "Sales Manager" --role manager --workspace-of legacy@invalid.local
.\.venv\Scripts\python -m backend.provision rep@example.com --name "Sales Rep" --workspace-of manager@example.com
```

Omit `--workspace-of` for a new workspace. Admins also have access to the server-configured live HubSpot connector. Provisioning prompts for a password. Settings supports changing a password and revokes all previous sessions.

Before upgrading, stop writers and back up SQLite with its backup API or PostgreSQL with `pg_dump -Fc`. Store the backup outside the repository, copy trusted model storage, and test the upgrade against a copy. Restore SQLite to the configured database path while the server is stopped. Restore a PostgreSQL dump into an empty replacement database with `pg_restore`, then switch the connection URL. Resolve any conflicting legacy CRM identities if the uniqueness migration reports a conflict.

## Authentication and optional integrations

Use a random `JWT_SECRET` of at least 32 characters. Development generates a process-local key when omitted. Active browser sessions can refresh after a restart. The access token stays in memory. The rotating refresh cookie is HttpOnly and SameSite Strict. Production enables Secure cookies. Browser-side refresh uses a shared lock across supported same-origin tabs. Requests to cookie-based auth endpoints require `X-SalesGenie-Request: 1`.

`LLM_PROVIDER=none` uses local fallbacks. Gemini prospect analysis needs `GEMINI_API_KEY`. Conversation and outreach providers support Gemini or OpenAI via `LLM_PROVIDER` and the selected provider key. Use `GEMINI_MODEL` or `OPENAI_MODEL` for your provider account's enabled model. Transcription requires `GROQ_API_KEY`. Use a bearer session and `X-Webhook-Key` matching `CRM_WEBHOOK_KEY` for generic inbound webhooks. SMTP uses STARTTLS and the SMTP settings in the environment sample. External sends occur only on confirmation.

## HubSpot contact sync

1. Sign in to a private SalesGenie workspace. Use only a HubSpot test account with the shared development demo. Choose one HubSpot portal per SalesGenie user because contact IDs are portal-specific.
2. Create a [HubSpot private app](https://developers.hubspot.com/docs/apps/legacy-apps/private-apps/overview) with `crm.objects.contacts.read` access. Use **CRM integrations → Connect HubSpot**, enter the token in the password field and choose **Verify connection**. No contact is imported by verification.
3. Choose **Preview contacts**, review the selected rows and confirm the number to sync. Repeat for subsequent pages. **Sync contacts** opens the preview again. Matching HubSpot IDs or email addresses update existing leads. If an ID matches a different email, check the portal and existing lead before retrying. This is a manual, one-way import. Nothing is written to HubSpot.
4. Choose **Disconnect** to end your personal connection. Verified personal tokens stay in server memory for up to 30 minutes per login. Signing out, changing the password or restarting the server also clears the connection. Use one backend worker for this mode. HTTPS is required outside local development. The demo login may connect only on loopback in development.

The existing administrator connector can use `HUBSPOT_ACCESS_TOKEN` on the server. Use **Test workspace access** and **Preview workspace contacts** to check and import. CSV import remains available without a live connection.

## Production deployment

The Compose stack serves HTTPS via Caddy, runs one FastAPI worker, stores relational data in PostgreSQL 16, and persists trusted model bundles. Ports 80 and 443 serve the proxy. The database stays on the internal network.

1. Point a hostname at the deployment host and allow inbound 80/443. Install Docker with Compose.
2. Copy `backend/.env.example` to `backend/.env` (or pass values via Compose/OS environment). Set `SALES_DOMAIN`, a URL-safe random `POSTGRES_PASSWORD` and a separate random `JWT_SECRET`. Generate each with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Configure only providers you intend to use.
3. Run `docker compose up -d --build` and `docker compose logs app proxy`. Verify HTTPS and `/health` on the configured hostname. Register a private account or run `docker compose exec app python -m backend.provision ...` to create a manager.
4. Back up the PostgreSQL and model volumes. The forecast model level, version, input fingerprint and predictions are also stored in the database.
