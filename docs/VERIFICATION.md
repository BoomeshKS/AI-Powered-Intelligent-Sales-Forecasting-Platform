# Verification record

Verified locally on Windows with Python 3.12, React/Vite, FastAPI, SQLite and PostgreSQL 16.4. No external email, CRM or AI provider was contacted during the acceptance suite.

| Command or journey | Observed result |
|---|---|
| `python -m pip install -r requirements.txt`, `python -m pip check` | Installed backend dependencies in a new virtual environment. Dependency check found no broken requirements. |
| `npm --prefix frontend ci`, `npm --prefix frontend run build` | Clean install from the lockfile. Vite compiled the production frontend. |
| `python -m backend.migrations`, `python -m backend.seed` | Fresh local schema and isolated demo account created. The real team milestone database also upgraded twice on a copy with its original lead IDs and score retained. |
| `python -m pytest -q backend/tests` | 37 tests passed on SQLite, including HubSpot read permissions, isolated connections, expiry, repeat imports, ID conflicts and rollback. Includes malformed and concurrent imports, refund arithmetic, missing cost, model evaluation, session revocation, cross-account isolation and migration. Chart tests cover filtered totals, zero and absent months, grouped categories, returns and reproducible sampling. |
| `python -m backend.tests.run_postgres` | In the earlier milestone run, 30 tests passed with the API backed by a disposable PostgreSQL 16.4 cluster. The two SQLite legacy migration fixtures remain SQLite-specific. |
| `python -m backend.scripts.train_model synthetic`, `python -m backend.scripts.evaluate_scoring synthetic` | Both commands completed. Seed 42, 3,000 generated records, 25% stratified holdout. Accuracy 88.93%, ROC AUC 0.9551 and Brier score 0.0842. |
| `python -m backend.scripts.benchmark` | 20/20 fixture prospects processed. Mean analysis 0.0307 s and mean outreach generation 0.0176 s on this machine with a warm model, local rules and editable templates. |
| `python -m backend.tests.browser_journey` | Headless Chrome drove a built frontend against an isolated HTTP server. Login, CSV preview/commit, filtered export, generated forecast, lead analysis, back navigation, direct-link reload, saved draft, restart persistence, phone iframe, logout and protected-route denial were exercised. |
| `node --test frontend/tests/voiceCommands.test.js frontend/tests/entryCommands.test.js` | Nine tests passed, covering sign-in phrases, partial speech, cancellation, role selection, search, voice command routing, unsupported commands and microphone error messages. |
| Mountain sign-in | Chrome checked the morning and night positions, click and keyboard card selection, removal of the login orb, and continuous use of the original video element across email and voice entry. Tests covered unsupported recognition, simulated permission denial, Back during listening and a simulated manager command. No authentication request fired before submission. |
| Accessibility and CRM | Chrome tested text size persistence, the typed fallback, simulated recognition, searching by voice, HubSpot verification, contact selection, paging and disconnect with simulated contacts. Live microphone and provider recognition were not exercised. |
| Responsive/theme pass | Twelve routes checked at 360, 390, 768, 1280 and 1440 CSS pixels in light, dark and system modes with reduced motion enabled. The run checked for page overflow, page exceptions and failed API responses. |
| Dashboard charts and motion | Chrome opened sales records from product, category and representative charts. Selecting an invoice updated its sales and profit, and selecting a heatmap cell displayed the exact amount. The browser loaded the bundled DM Sans font and exercised the dashboard entrance and scroll reveal with motion enabled and reduced. |

## Financial and model evidence

A two-line fixture sells two units at ₹100.20 with a ₹5 discount, then refunds one unit with a ₹2.50 discount reversal. Net sales are ₹97.70, cost ₹30.10, gross profit ₹67.60. A separate fixture verifies that editing catalog costs preserves booked profit and moving an opportunity to Won preserves invoice revenue. A missing cost produces an unavailable gross-profit total.

On the deterministic 26-week dataset, the saved four-week revenue forecast uses data through 1 November 2026. The last-week baseline had MAE ₹13,806.25. The four-week mean had MAE ₹11,128.125 and RMSE ₹13,979.9242 across 48 rolling predictions. These errors are per weekly observation. The forecast has no estimated prediction interval.

The [migration fixture](../backend/tests/fixtures/legacy_salesgenie.sql) recreates the original SQLite schema with four synthetic leads, one insight and one score. The test runs the upgrade twice and checks that lead IDs, names and insight links survive, conversion percentages are scaled only once and each lead gets an owner.

## Acceptance boundaries

- Prospect processing and timings above were measured on deterministic fixtures, with no network provider latency. Business-user acceptance, real-data lead accuracy and the 85% satisfaction goal need a representative labeled dataset and actual user evaluation.
- CRM file replay, authenticated webhook denial, saved conversation workflows, extracted/template fallbacks, and missing transcription configuration were tested. Live HubSpot, Groq, Gemini/OpenAI and SMTP require the team's credentials and explicit external test actions.
- The browser suite drives the UI for imports, reports, forecasts and lead analysis. It uses authenticated HTTP for the lead/deal stage writes, meeting and saved-draft steps, then restarts the server and checks persisted records. It samples keyboard interaction. A full assistive-technology audit and physical-device testing remain outside these results.
- PostgreSQL was tested natively. Docker/Caddy, a hosted DNS name, public TLS issuance and production provider connectivity have not been exercised here. The deployment configuration and operator steps are in the README.
- Python emits deprecation and optimizer-option warnings from the existing stack during tests. The reported runs had zero failures.
