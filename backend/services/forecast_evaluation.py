"""Time-ordered holdout evaluation for the monthly sales/revenue forecasts."""
import math
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from backend.services.sales_forecasting import load_monthly_sales
from backend.services.revenue_analysis import load_revenue_data


def _metrics(actual, predicted):
    a = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    error = a - p
    nonzero = np.abs(a) > 1e-9
    return {
        "mae": round(float(np.mean(np.abs(error))), 2),
        "rmse": round(float(math.sqrt(np.mean(error ** 2))), 2),
        "mape_percentage": round(float(np.mean(np.abs(error[nonzero] / a[nonzero])) * 100), 2) if nonzero.any() else None,
        "observations": int(len(a)),
    }


def evaluate_forecasts(holdout_months: int = 12):
    """Fit on earlier months and score the most recent holdout months."""
    if not 3 <= holdout_months <= 18:
        raise ValueError("holdout_months must be between 3 and 18")
    monthly = load_revenue_data()
    if len(monthly) <= holdout_months + 23:
        raise ValueError("Not enough history for a seasonal holdout evaluation")
    train = monthly.iloc[:-holdout_months]
    test = monthly.iloc[-holdout_months:]
    results = {}
    for column, label in (("Sales", "revenue"), ("Profit", "profit")):
        model = ExponentialSmoothing(train[column], trend="add", seasonal="add", seasonal_periods=12, initialization_method="estimated")
        fitted = model.fit(optimized=True)
        pred = fitted.forecast(holdout_months)
        results[label] = _metrics(test[column].values, pred.values)
    results["evaluation_method"] = "chronological holdout; model trained on earlier months and tested on latest months"
    results["holdout_start"] = test.index[0].strftime("%Y-%m")
    results["holdout_end"] = test.index[-1].strftime("%Y-%m")
    results["training_months"] = int(len(train))
    results["holdout_months"] = int(len(test))
    results["data_note"] = "Metrics describe this bundled sample dataset only; they do not guarantee future business accuracy."
    return results
