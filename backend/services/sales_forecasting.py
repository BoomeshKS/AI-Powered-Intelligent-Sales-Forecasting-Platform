
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


# Dataset location
DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "superstoreSales.csv"
)


def load_monthly_sales():
    """Load transaction data and aggregate sales by month."""

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Sales dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH, encoding="latin1")

    required_columns = {"Order Date", "Sales"}
    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Dataset is missing columns: {missing}"
        )

    df["Order Date"] = pd.to_datetime(
        df["Order Date"], errors="coerce"
    )
    df["Sales"] = pd.to_numeric(
        df["Sales"], errors="coerce"
    )

    df = df.dropna(subset=["Order Date", "Sales"])

    monthly_sales = (
        df.set_index("Order Date")["Sales"]
        .resample("MS")
        .sum()
        .asfreq("MS", fill_value=0)
    )

    if len(monthly_sales) < 24:
        raise ValueError(
            "At least 24 months of sales data are required."
        )

    return monthly_sales


def forecast_sales(forecast_months=6):
    """Forecast future monthly sales."""

    if not isinstance(forecast_months, int):
        raise ValueError("forecast_months must be an integer.")

    if not 1 <= forecast_months <= 12:
        raise ValueError(
            "forecast_months must be between 1 and 12."
        )

    monthly_sales = load_monthly_sales()

    # Seasonal forecasting when sufficient history is available
    model = ExponentialSmoothing(
        monthly_sales,
        trend="add",
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated"
    )

    fitted_model = model.fit(optimized=True)

    predictions = fitted_model.forecast(forecast_months)
    predictions = predictions.clip(lower=0)

    forecast_data = [
        {
            "month": date.strftime("%Y-%m"),
            "predicted_sales": round(float(value), 2)
        }
        for date, value in predictions.items()
    ]

    return {
        "historical_months": len(monthly_sales),
        "forecast_months": forecast_months,
        "total_historical_sales": round(
            float(monthly_sales.sum()), 2
        ),
        "forecast": forecast_data
    }


def forecast_deals(forecast_months=6):
    """Forecast monthly distinct orders (a deal-volume proxy in this dataset)."""
    if not isinstance(forecast_months, int) or not 1 <= forecast_months <= 12:
        raise ValueError("forecast_months must be between 1 and 12")
    df = pd.read_csv(DATA_PATH, encoding="latin1")
    if not {"Order Date", "Order ID"}.issubset(df.columns):
        raise ValueError("Dataset needs Order Date and Order ID columns")
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df = df.dropna(subset=["Order Date", "Order ID"])
    monthly = df.set_index("Order Date").resample("MS")["Order ID"].nunique().asfreq("MS", fill_value=0)
    if len(monthly) < 24:
        raise ValueError("At least 24 months of order history are required")
    fitted = ExponentialSmoothing(monthly, trend="add", seasonal="add", seasonal_periods=12, initialization_method="estimated").fit(optimized=True)
    predictions = fitted.forecast(forecast_months).clip(lower=0)
    return [{"month":d.strftime("%Y-%m"),"predicted_deals":int(round(float(v)))} for d,v in predictions.items()]
