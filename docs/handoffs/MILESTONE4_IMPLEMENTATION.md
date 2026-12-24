> Historical team handoff. See [the final delivery README](../../README.md) for the current app, API and setup.

# SalesGenie AI – Milestone 4 AI / Front-end Handoff

## What is implemented

### Sales and financial prediction
- `GET /api/dashboard/forecast?months=6` – monthly sales forecast (Holt-Winters additive trend + seasonality).
- `GET /api/dashboard/revenue-forecast?months=6` – separate monthly revenue and profit forecasts.
- `GET /api/dashboard/forecast-evaluation?holdout_months=12` – chronological holdout MAE, RMSE and MAPE for revenue and profit.
- `sales_forecast.forecast_deals[]` – monthly distinct-order volume forecast (sample transaction proxy).
- `GET /api/dashboard/overview?months=6` – combined dashboard payload; `months` accepts 1–12.

### Historical analysis and dashboard chart data
- `GET /api/dashboard/analytics` – KPI totals, distinct order count, monthly revenue/profit/order series, product category/subcategory, top products, region and optional salesperson performance.
- `GET /api/dashboard/insights` – rule-based strategic business insights and recommendations.
- Frontend `Sales Forecasting` page renders KPI cards and SVG charts for revenue, profit, orders/deals, forecast revenue, forecast profit, product categories, top products and regions.
- Salesperson chart is shown only if an owner/salesperson column exists in the data; no synthetic salesperson names or values are fabricated.

### Lead / conversation intelligence
- Existing lead scoring model provides lead conversion probability estimates.
- `POST /api/conversations/predict-deal` accepts `{ "lead_id": 1, "transcript": "..." }`, runs the existing conversation analyzer, and returns the lead model probability alongside transcript sentiment, summary, objections and action items.
- Important: the probability is from the existing lead scoring model; transcript analysis is contextual evidence and is not a separately trained transcript-to-deal model.

## API contract for front-end integration

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard/overview?months=6` | Combined dashboard payload |
| GET | `/api/dashboard/analytics` | Historical chart series + product/region/salesperson analysis |
| GET | `/api/dashboard/forecast?months=6` | Sales prediction series |
| GET | `/api/dashboard/revenue-forecast?months=6` | Revenue and profit prediction series |
| GET | `/api/dashboard/insights` | LLM strategic recommendations (rule fallback if no API key) |
| GET | `/api/dashboard/forecast-evaluation?holdout_months=12` | Holdout MAE/RMSE/MAPE |
| POST | `/api/conversations/predict-deal` | Lead probability + transcript context |

### Dashboard response fields
- `sales_analytics.total_sales`, `total_profit`, `total_deals`, `total_records`
- `sales_analytics.monthly_performance[]`: `{month, revenue, profit, deals}`
- `sales_analytics.category_performance[]`: `{product_category, total_sales, total_profit, total_orders}`
- `sales_analytics.top_10_products[]`: `{product_name, total_sales, total_profit, total_orders}`
- `sales_analytics.region_performance[]`: `{region, total_sales, total_profit, total_orders}`
- `sales_analytics.salesperson_field_available`, `salesperson_field`, `salesperson_performance[]`
- `revenue_forecast.forecast[]`: `{month, predicted_revenue, predicted_profit}`
- `sales_forecast.forecast[]`: `{month, predicted_sales}`; `sales_forecast.forecast_deals[]`: `{month, predicted_deals}`
- `forecast_evaluation.revenue` and `.profit`: `{mae, rmse, mape_percentage, observations}`
- `strategic_insights.strategic_insights[]`: `{type, title, message, recommendation}`

## Source data and presentation caveats

The supplied sample Superstore data has 8,399 transaction rows, 48 monthly periods, 5,496 distinct order IDs, total sales of **$14,915,600.82** and total profit of **$1,521,767.98**. The figures are sample historical data in USD, not the team's actual business results.

- “Deals” is represented by distinct order IDs in this transaction dataset. It is not a CRM pipeline opportunity count.
- There is no salesperson/employee/owner column. Connect CRM owner data or add a real salesperson column to enable that breakdown.
- Strategic insights use the configured LLM provider when `GEMINI_API_KEY` or `OPENAI_API_KEY` is set; without a key, a rule-based fallback is returned and labelled.
- Holt-Winters forecasts are statistical estimates. They have not yet been independently validated on a holdout period; do not present them as guaranteed or quote accuracy metrics.
- Lead conversion scores use the existing model. Its initial synthetic training pipeline does not establish real-world accuracy. Evaluate/calibrate with real closed-won and closed-lost outcomes.
- Conversation analysis uses the configured LLM provider where available, with a clearly labelled extractive fallback. Transcript-derived probability is not trained directly on transcripts.
- The WhatsApp image's “5 lakhs in Sales / 6 lakhs” text is not used as a target because its currency, period and metric definition are unspecified.
- The screenshot also mentions a unique generated username/login. This package does not add secure authentication; a random display username is not authentication.

## Run locally

Backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

API docs: `http://localhost:8000/docs`

## Suggested teammate integration sequence
1. Pull the `SalesGenie-Milestone-4-AI-Handoff.zip` project.
2. Run backend and open `/docs` to verify the six endpoints above.
3. Connect dashboard components to `GET /api/dashboard/overview?months=6` (or use the individual endpoints).
4. Use `monthly_performance` for historical line charts and `forecast` arrays for predicted series; visually distinguish actual and predicted values.
5. Do not render salesperson metrics unless `salesperson_field_available` is true.
6. Use `POST /api/conversations/predict-deal` only after a lead has been scored; display its limitation text beside the probability.
