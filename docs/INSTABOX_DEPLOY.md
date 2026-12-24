# Hosting SalesGenie AI Backend on InstaBox + Frontend on Firebase

This guide connects:
- **Frontend:** Firebase Hosting (`https://<YOUR_PROJECT_ID>.web.app`)
- **Backend:** InstaBox (`instabox.sh`) with your custom HTTPS subdomain (e.g., `https://api.yourdomain.com`)
- **Database:** Neon PostgreSQL (`postgresql://...?sslmode=require`)
- **Integrations:** Gemini AI, HubSpot CRM, Resend Email

> **Auto-pause heads-up:** Free/standard InstaBox sandboxes pause automatically after idle periods (e.g., 30 minutes). That works for demos and testing; for 24/7 always-on traffic, confirm your InstaBox plan keeps the machine active (or use an always-on host).

---

## 1. Prepare your Neon PostgreSQL database

1. Create a project at [neon.tech](https://neon.tech).
2. Copy the **Pooled** or **Direct** connection string:
   ```
   postgresql://USER:PASSWORD@ep-xxxx.region.aws.neon.tech/neondb?sslmode=require
   ```
3. SalesGenie automatically normalizes `postgres://` / `postgresql://` to `postgresql+psycopg2://` and recycles idle connections (`pool_recycle=300`).

---

## 2. Create and connect to your InstaBox machine

From your local terminal (with the InstaBox CLI installed and authenticated):

```bash
# Create or list your machine
instabox list
instabox ssh <machine-name>
```

---

## 3. Deploy the backend on InstaBox

### Option A — Docker (recommended, uses `backend/Dockerfile`)

Inside the InstaBox machine:

```bash
git clone <YOUR_GITHUB_REPO_URL> salesgenie
cd salesgenie

# Create .env.prod with your real production secrets (never commit it)
cat << 'EOF' > .env.prod
APP_ENV=production
PORT=8000
JWT_SECRET=<USE_THE_JWT_SECRET_FROM_YOUR_backend/.env>
DATABASE_URL=postgresql://USER:PASSWORD@YOUR-NEON-HOST.neon.tech/neondb?sslmode=require
CORS_ORIGINS=https://YOUR_FIREBASE_PROJECT_ID.web.app,https://YOUR_FIREBASE_PROJECT_ID.firebaseapp.com
COOKIE_SAMESITE=none
COOKIE_SECURE=true
LLM_PROVIDER=gemini
GEMINI_API_KEY=<YOUR_GEMINI_API_KEY>
GEMINI_MODEL=gemini-2.5-flash
HUBSPOT_ACCESS_TOKEN=<YOUR_HUBSPOT_TOKEN>
RESEND_API_KEY=<YOUR_RESEND_API_KEY>
RESEND_FROM=SalesGenie <noreply@yourdomain.com>
EOF

# Build the backend-only image (fast — skips Node/frontend build)
docker build -f backend/Dockerfile -t salesgenie-api backend

# Persistent volume for trained ML models
docker volume create salesgenie_models

# Run the API (auto-runs database migrations on startup)
docker run -d --restart unless-stopped \
  --name salesgenie-api \
  --env-file .env.prod \
  -v salesgenie_models:/var/lib/salesgenie/models \
  -p 8000:8000 \
  salesgenie-api

# Check logs & health
docker logs -f salesgenie-api
curl http://127.0.0.1:8000/health
```

Expected response:
```json
{"status":"ok","schema_version":2}
```

### Option B — Direct Python venv (no Docker)

```bash
git clone <YOUR_GITHUB_REPO_URL> salesgenie
cd salesgenie
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# Put the same variables above into backend/.env, then start:
chmod +x backend/start.sh
nohup ./backend/start.sh > salesgenie.log 2>&1 &

curl http://127.0.0.1:8000/health
```

---

## 4. Publish port 8000 to HTTPS & attach your subdomain

1. Publish port `8000` using InstaBox's built-in HTTPS proxy:
   ```bash
   instabox port publish <machine-name> 8000 --name "SalesGenie API"
   ```
   (Or run `instabox-port publish 8000 --name "SalesGenie API"` from inside the box.)

   This prints a public HTTPS URL like:
   ```
   https://8000-<machine-id>.instabox.sh
   ```
   Verify it works:
   ```bash
   curl https://8000-<machine-id>.instabox.sh/health
   ```

2. Attach your custom subdomain (e.g., `api.yourdomain.com`):
   - **Via InstaBox custom domain settings** (if enabled on your plan): add `api.yourdomain.com` mapped to port `8000` and create the `CNAME` record InstaBox provides in your DNS provider (Namecheap / Cloudflare / GoDaddy).
   - **Via Cloudflare DNS Proxy** (works with any custom domain if you want HTTPS on your own subdomain): add a `CNAME` record for `api` pointing to the InstaBox hostname (`8000-<machine-id>.instabox.sh`) with proxy enabled (or configure origin routing in your DNS/reverse proxy), and verify `https://api.yourdomain.com/health`.

---

## 5. Build & deploy the frontend to Firebase Hosting

Back on your Windows laptop:

1. Update `frontend/.env`:
   ```env
   VITE_API_URL=https://api.yourdomain.com/api
   ```
   *(Use your exact InstaBox HTTPS URL + `/api`, no trailing slash.)*
2. Update `frontend/.firebaserc` with your Firebase project ID.
3. Build and deploy from `frontend/`:
   ```powershell
   cd frontend
   npm.cmd run build
   npx firebase-tools login
   npx firebase-tools deploy --only hosting
   ```
4. Open `https://<YOUR_PROJECT_ID>.web.app`, register an account, and confirm DevTools → Network shows API calls succeeding against `https://api.yourdomain.com/api/...`.

---

## 6. Quick troubleshooting

| Symptom | Fix |
| --- | --- |
| **CORS error in browser** | Ensure `CORS_ORIGINS` on InstaBox has the exact `https://<PROJECT_ID>.web.app` origin (no trailing slash). Restart the container after changing env vars. |
| **Logged out on page refresh** | Ensure both frontend and backend use `https://`, and InstaBox has `COOKIE_SAMESITE=none` and `COOKIE_SECURE=true`. (Safari/Brave strict blockers may block cross-site cookies; using a custom frontend subdomain like `app.yourdomain.com` with `COOKIE_SAMESITE=lax` avoids that completely.) |
| **`/health` fails after deploy** | Run `docker logs salesgenie-api` — usually a missing `JWT_SECRET` (min 32 chars) or typo in Neon `DATABASE_URL`. |
| **Email returns 502** | Verify `RESEND_API_KEY` and that `RESEND_FROM` uses a verified Resend domain (or `onboarding@resend.dev` for testing only). |
| **Updating backend after `git push`** | On InstaBox: `git pull && docker build -f backend/Dockerfile -t salesgenie-api backend && docker rm -f salesgenie-api && docker run -d --restart unless-stopped --name salesgenie-api --env-file .env.prod -v salesgenie_models:/var/lib/salesgenie/models -p 8000:8000 salesgenie-api`. |
