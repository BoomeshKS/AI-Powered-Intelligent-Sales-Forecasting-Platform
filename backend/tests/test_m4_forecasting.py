from backend.services.forecast_evaluation import evaluate_forecasts
from backend.services.sales_forecasting import forecast_deals, forecast_sales
from backend.services.sales_analytics import get_sales_analytics


def test_sales_and_deal_forecasts_return_requested_horizon():
    assert len(forecast_sales(3)["forecast"]) == 3
    deals = forecast_deals(3)
    assert len(deals) == 3
    assert all(x["predicted_deals"] >= 0 for x in deals)


def test_holdout_evaluation_contains_error_metrics():
    result = evaluate_forecasts(12)
    assert result["holdout_months"] == 12
    for metric in ("revenue", "profit"):
        assert result[metric]["mae"] >= 0
        assert result[metric]["rmse"] >= 0
        assert result[metric]["observations"] == 12


def test_sales_analytics_has_chart_series_and_real_salesperson_availability():
    result = get_sales_analytics()
    assert result["total_records"] > 0
    assert result["total_deals"] > 0
    assert result["monthly_performance"]
    # This dataset does not include an employee/owner column; do not fabricate names.
    assert result["salesperson_field_available"] is False
    assert result["salesperson_performance"] == []
