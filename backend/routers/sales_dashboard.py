
from fastapi import APIRouter, HTTPException, Query

from backend.services.sales_forecasting import forecast_sales, forecast_deals
from backend.services.revenue_analysis import forecast_revenue_profit
from backend.services.sales_analytics import get_sales_analytics
from backend.services.strategic_insights import generate_strategic_insights
from backend.services.forecast_evaluation import evaluate_forecasts


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Reference dataset only · Superstore USD"]
)


@router.get("/forecast")
def sales_forecast(
    months: int = Query(default=6, ge=1, le=12)
):
    """Get future monthly sales predictions."""

    try:
        return forecast_sales(months)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/revenue-forecast")
def revenue_forecast(
    months: int = Query(default=6, ge=1, le=12)
):
    """Get future revenue and profit predictions."""

    try:
        return forecast_revenue_profit(months)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/analytics")
def sales_analytics():
    """Get product, category and region performance."""

    try:
        return get_sales_analytics()
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/forecast-evaluation")
def forecast_evaluation(holdout_months: int = Query(default=12, ge=3, le=18)):
    """Evaluate revenue and profit forecasts on a chronological holdout."""
    try:
        return evaluate_forecasts(holdout_months)
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/insights")
def strategic_insights():
    """Get strategic business insights."""

    try:
        return generate_strategic_insights()
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get("/overview")
def dashboard_overview(
    months: int = Query(default=6, ge=1, le=12)
):
    """Get all Milestone 4 dashboard information for the selected horizon."""

    try:
        return {
            "dataset_label":"Superstore historical sample (USD)",
            "sales_forecast": {**forecast_sales(months), "forecast_deals": forecast_deals(months)},
            "revenue_forecast": forecast_revenue_profit(months),
            "sales_analytics": get_sales_analytics(),
            "strategic_insights": generate_strategic_insights(),
            "forecast_evaluation": evaluate_forecasts(12)
        }
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
