# Data and metrics

All ledger amounts use INR, fixed-point decimal columns and tax-exclusive values. Calendar dates in an import are business dates as supplied. Server-generated dates and database timestamps use UTC. For comparisons the API uses an immediately preceding range of equal calendar length. Empty prior periods and nonpositive revenue denominators have no growth percentage.

```mermaid
erDiagram
    USER ||--o{ LOGIN_SESSION : authenticates
    USER ||--o{ LEAD : owns
    LEAD ||--o{ COMPANY_INSIGHT : researches
    LEAD ||--o{ LEAD_SCORE : qualifies
    LEAD ||--o{ OUTREACH_CAMPAIGN : contacts
    OUTREACH_CAMPAIGN ||--o{ ENGAGEMENT_EVENT : tracks
    LEAD ||--o{ SALES_CONVERSATION : discusses
    LEAD ||--o{ FOLLOWUP : requires
    LEAD ||--o{ CRM_CONTACT_MAPPING : maps
    LEAD ||--o{ DEAL : pursues
    PRODUCT ||--o{ DEAL : prices
    PRODUCT ||--o{ SALE : classifies
    IMPORT_BATCH ||--o{ SALE : records
    USER ||--o{ TARGET : sets
    USER ||--o{ FORECAST_RUN : generates
    USER ||--o{ CRM_SYNC_LOG : imports
```

Registration creates a private workspace and salesperson account. Each domain record has an owner. Managers and admins can query their workspace membership group. A rep can query their own records. Operators add members with the provisioning CLI. Imported rep names preserve source-system attribution independently of login identity. Products have current catalog pricing. Transactions and opportunities capture their own prices. A deal describes one product and quantity. Use a distinct transaction reference for each invoice line.

## Sales CSV

Download the template in Sales records or use `frontend/public/templates/sales.csv`. Open **Map CSV columns** to match external headers. A batch accepts UTF-8 or UTF-8 with BOM, up to 4 MiB and 10,000 lines. The import is atomic. Preview validates without writing. Correct all reported errors before committing. The API reports up to 50 errors per attempt. Unique owner/file checksum and owner/reference constraints protect concurrent commits. Duplicate references require reconciliation in the source data.

| Column | Meaning |
|---|---|
| reference | Stable invoice-line or refund-line identifier, maximum 100 characters |
| sold_on | Historical business date in YYYY-MM-DD format |
| sku, product, category | Stable catalog code, display name and category. A code must have one consistent identity per owner |
| rep | Salesperson credited on this transaction |
| quantity | Signed nonzero integer. Use a negative quantity for a return |
| unit_price | Transaction-time gross price per unit, up to two decimals |
| unit_cost | Transaction-time cost per unit. Leave blank when unknown |
| discount | Absolute line discount before tax. For returns, enter the discount originally applied to the returned units |
| currency | INR. Convert source data using your accounting convention before uploading |

## Metric dictionary

| API field | Definition and applicability |
|---|---|
| summary.revenue | Sum of quantity × snapshot unit price − signed discount. Negative quantities reverse sales. Revenue is recognized on imported transaction dates. Closing a deal alone contributes zero revenue. |
| summary.cost, profit | Sum of quantity × cost, and net sales less this COGS. A missing cost makes both totals unavailable for the affected selection. |
| summary.margin | Gross profit / positive net sales. Operating expenses are outside the ledger. |
| units, lines | Net units after returns and number of invoice lines. |
| products, reps | Source-attributed sales totals. Product growth compares the same SKU across adjacent periods. Dense rep ranks share a rank on equal net sales. Names break display-order ties. |
| won | Count of won opportunities by actual close date. Open opportunities are dated by expected close. |
| pipeline, weighted_pipeline | Total open opportunity value after discounts. Weighted estimate uses each deal’s explicitly entered win probability in [0,1]. Any missing weight leaves the estimate unavailable. |
| cohort, converted | Leads created in the selected window, with source filtering. Converted counts leads currently at Closed Won in this cohort. |
| expected_conversions | Sum of calibrated intake probabilities for eligible open leads younger than 90 days. Requires a time-separated CRM calibration and holdout score better than the constant prevalence baseline. Empty or unsupported cohorts yield null. |
| targets | Rep revenue in the intersection of target period and selected dates, divided by the full target. Matching ledger filters apply to credited revenue. |
| forecast | Weekly point estimate in the selected unit. Revenue, profit and units use invoice history. Wins use closed-won opportunities. |
| tasks | Due or overdue open follow-ups scoped to the account. Completing, dismissing or snoozing seven days is persisted. |

Date, rep, SKU and category filter invoice-based measures and CSV export. Source and stage apply to linked opportunities, source also applies to the lead cohort. The header identifies INR. The ledger has no lead identifier. Deal/source filters consequently cannot be applied to historical invoice lines. Lead cohorts have no product attribution. The due queue has its own time window.

## Models and optional providers

The sales model bins complete Monday–Sunday weeks. In the selected transaction window, an internal week without activity contributes zero. Import continuous history for the business being analyzed. The first and last partial weeks are excluded. At least 90 calendar days, eight observed active weeks and enough complete weeks for the selected horizon are required. Rolling validation compares last week with the latest four-week mean at horizons of 1, 4 or 8 weeks. MAE selects the model and RMSE is also reported. The run persists its history, filter values, cutoff, data fingerprint, algorithm version, fitted level, errors and points. Both models extrapolate a level. The app displays point estimates. Re-run after importing new transactions.

Lead qualification blends profile rules and logistic regression. The deterministic synthetic model exercises the pipeline. Its holdout score describes synthetic labels. Real training uses intake snapshots and first win within 90 days. Separate chronological fitting, sigmoid calibration and holdout cohorts allow 90 days for labels to mature between stages. Historical records without snapshots cannot train this model. The feature chart shows standardized linear contributions. Stage changes or post-outcome engagements must never be used as intake features.

Company research uses rules or Gemini. Outreach uses editable templates or the configured LLM. Meetings accept pasted or uploaded transcripts, with optional Groq audio transcription. The extractive fallback quotes the discussion and creates a review task, leaving unsupported meeting commitments empty. Saved meeting follow-ups are drafts. Radar reads notes. HubSpot live preview uses either a private app token verified for the current login or the administrator’s server token. Personal tokens stay out of the database and expire after 30 minutes in server memory. Preview and confirmation work with live reads and HubSpot or Salesforce CSV files. HubSpot imports preserve existing stages and missing optional fields. A conflicting email on a linked contact blocks the batch. CRM mapping identity is owner, platform and external ID. The authenticated webhook also requires the shared X-Webhook-Key header. SMTP sends require explicit confirmation. An unconfigured server leaves the draft available. An external send is a separate human-recorded event. Open, click, reply and bounce counts depend on recorded observations.
