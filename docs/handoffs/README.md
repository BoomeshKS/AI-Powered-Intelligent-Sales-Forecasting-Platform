# Earlier milestone handoffs

These notes describe the original Superstore analytics and frontend integration. For current setup, use the [project README](../../README.md). The [data guide](../DATA.md) covers the current workspace ledger.

| Document | Contents |
| --- | --- |
| [Frontend handoff](FRONTEND_HANDOFF.md) | Dashboard fields and chart mapping |
| [AI status](MILESTONE4_AI_STATUS.md) | Model coverage, data limits and demo guidance |
| [Milestone 4 implementation](MILESTONE4_IMPLEMENTATION.md) | Historical analytics, forecasting endpoints and evaluation |
| [Example response](frontend-integration-sample.json) | Sample API data for the original frontend |

Earlier UI components live in [frontend/src/legacy](../../frontend/src/legacy). The active screens live in [frontend/src/features](../../frontend/src/features). For older Python scripts that import `models`, `database`, `schemas` or `intelligence` directly, the [compatibility modules](../../backend/compat) can be added to the Python import path alongside the repository root. New code should import from `backend`.
