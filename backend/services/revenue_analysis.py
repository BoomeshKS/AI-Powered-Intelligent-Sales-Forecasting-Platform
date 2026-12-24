
from pathlib import Path

import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "superstoreSales.csv"
)


def load_revenue_data():
    """Load sales and profit data and aggregate monthly."""

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH, encoding="latin1")

    required_columns = {"Order Date", "Sales", "Profit"}
    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Dataset is missing columns: {missing}"
        )

    df["Order Date"] = pd.to_datetime(
        df["Order Date"], errors="coerce"
    )

    for column in ["Sales", "Profit"]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df = df.dropna(
        subset=["Order Date", "Sales", "Profit"]
    )

    monthly = (
        df.set_index("Order Date")[["Sales", "Profit"]]
        .resample("MS")
        .sum()
        .asfreq("MS", fill_value=0)
    )

    return monthly


def forecast_series(series, forecast_months):
    """Forecast one monthly financial metric."""

    model = ExponentialSmoothing(
        series,
        trend="add",
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated"
    )

    fitted_model = model.fit(optimized=True)

    predictions = fitted_model.forecast(forecast_months)

    return predictions


def forecast_revenue_profit(forecast_months=6):
    """Forecast future sales revenue and profit."""

    if not isinstance(forecast_months, int):
        raise ValueError(
            "forecast_months must be an integer."
        )

    if not 1 <= forecast_months <= 12:
        raise ValueError(
            "forecast_months must be between 1 and 12."
        )

    monthly = load_revenue_data()

    if len(monthly) < 24:
        raise ValueError(
            "At least 24 months of data are required."
        )

    sales_forecast = forecast_series(
        monthly["Sales"], forecast_months
    )

    profit_forecast = forecast_series(
        monthly["Profit"], forecast_months
    )

    results = []

    for date in sales_forecast.index:
        results.append({
            "month": date.strftime("%Y-%m"),
            "predicted_revenue": round(
                max(0, float(sales_forecast.loc[date])), 2
            ),
            "predicted_profit": round(
                float(profit_forecast.loc[date]), 2
            )
        })

    return {
        "historical_months": len(monthly),
        "total_historical_revenue": round(
            float(monthly["Sales"].sum()), 2
        ),
        "total_historical_profit": round(
            float(monthly["Profit"].sum()), 2
        ),
        "forecast_months": forecast_months,
        "forecast": results
    }
