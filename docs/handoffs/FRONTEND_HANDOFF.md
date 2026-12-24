> Historical team handoff. See [the final delivery README](../../README.md) for the current app, API and setup.

# Front-end teammate handoff

## Start here
Use `GET http://localhost:8000/api/dashboard/overview?months=6` to get the dashboard's complete data in one request. Change `months` to 3, 6, 9 or 12. Swagger docs are at `/docs`.

## Chart mapping
- Revenue trend: `sales_analytics.monthly_performance[].revenue`
- Profit trend: `sales_analytics.monthly_performance[].profit`
- Deals/orders trend: `sales_analytics.monthly_performance[].deals`
- Predicted sales: `sales_forecast.forecast[].predicted_sales`
- Predicted deals/orders: `sales_forecast.forecast_deals[].predicted_deals`
- Forecast evaluation: `forecast_evaluation.revenue` and `forecast_evaluation.profit` (MAE, RMSE, MAPE)
- Predicted revenue: `revenue_forecast.forecast[].predicted_revenue`
- Predicted profit: `revenue_forecast.forecast[].predicted_profit`
- Category/product/region: `sales_analytics.category_performance`, `top_10_products`, `region_performance`
- Salesperson: render only if `sales_analytics.salesperson_field_available === true`
- Business recommendations: `strategic_insights.strategic_insights`

Keep historical and predicted chart segments visually distinct. All supplied sample sales figures are USD.

## Conversation prediction
Call `POST /api/conversations/predict-deal` with JSON `{ "lead_id": 1, "transcript": "At least 20 characters..." }`. A lead must already have a score. It returns the original `lead_model_score` and an explainable `predicted_deal_readiness_score` heuristic adjusted for transcript sentiment, objections and agreed action items. This is NOT a calibrated probability or a transcript-trained model. Display `score_method`, `score_factors` and `limitations`.

## Important data caveats
- “Deals” means distinct order IDs in the supplied sample transaction file, not open CRM pipeline deals.
- No salesperson column exists in the sample file, so no salesperson breakdown can be populated until CRM owner data is connected.
- Strategic recommendations use the configured Gemini/OpenAI provider when an API key is configured; otherwise the endpoint clearly reports a rule-based fallback.
- Forecasts now include a chronological 12-month holdout evaluation (`/api/dashboard/forecast-evaluation`). Metrics apply only to the bundled sample dataset, not future business accuracy.
- The sample dataset is USD and is not the team's real business data.

## Build verification
Backend Python compilation and all 17 existing backend tests passed (`PYTHONPATH=.:routers pytest -q`). Forecast services, deal-count forecasts, analytics, evaluation and route registration were smoke-tested. Frontend dependencies were not installed in this environment; run `npm install` and `npm run build` on the teammate's machine before integration/demo.
