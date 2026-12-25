
from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"

# ==================== LOAD DATA ====================

orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

stores = pd.read_csv(RAW / "stores.csv")

with open(RAW / "cost_sheet.json") as file:
    costs = json.load(file)

night = orders[
    orders["since_launch"]
    & orders["hour_band"].eq("Night")
].copy()


# ==================== WEEKLY DEMAND ====================

weekly = (
    night.groupby("week")
    .agg(
        night_orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        total_margin=("contribution_margin", "sum")
    )
    .reset_index()
    .sort_values("week")
)

weekly["margin_per_order"] = (
    weekly["total_margin"] / weekly["night_orders"]
)

print("\n========== HISTORICAL WEEKLY DEMAND ==========")

print(weekly.round(2).to_string(index=False))

assert weekly["week"].tolist() == list(range(9, 17))
assert weekly["night_orders"].sum() == len(night)

values = weekly["night_orders"].to_numpy(dtype=float)


# ==================== FORECASTING MODELS ====================

def naive_forecast(history, horizon=1):

    return np.repeat(history[-1], horizon)


def moving_average_forecast(history, horizon=1):

    history = list(history)
    predictions = []

    for _ in range(horizon):

        prediction = np.mean(history[-3:])

        predictions.append(prediction)
        history.append(prediction)

    return np.array(predictions)


def linear_trend_forecast(history, horizon=1):

    x = np.arange(len(history))

    slope, intercept = np.polyfit(
        x, history, 1
    )

    future_x = np.arange(
        len(history),
        len(history) + horizon
    )

    return np.maximum(
        slope * future_x + intercept,
        0
    )


models = {
    "Naive": naive_forecast,
    "Moving Average": moving_average_forecast,
    "Linear Trend": linear_trend_forecast
}


# ==================== MODEL EVALUATION ====================

evaluation = []
backtest_rows = []

for name, model in models.items():

    actual = []
    predicted = []

    # Start with four training weeks
    # and predict the next unseen week.

    for i in range(4, len(values)):

        history = values[:i]

        prediction = float(
            model(history, 1)[0]
        )

        actual.append(values[i])
        predicted.append(prediction)

        backtest_rows.append({
            "model": name,
            "week": int(weekly.iloc[i]["week"]),
            "actual_orders": values[i],
            "predicted_orders": prediction,
            "error": values[i] - prediction
        })

    actual = np.array(actual)
    predicted = np.array(predicted)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    mape = np.mean(
        np.abs(errors / actual)
    ) * 100

    evaluation.append({
        "model": name,
        "mae": mae,
        "rmse": rmse,
        "mape_pct": mape
    })


evaluation = (
    pd.DataFrame(evaluation)
    .sort_values("mae")
    .reset_index(drop=True)
)

backtest = pd.DataFrame(backtest_rows)

best_model_name = evaluation.iloc[0]["model"]

best_model = models[best_model_name]

print("\n========== MODEL EVALUATION ==========")

print(
    evaluation.round(4).to_string(index=False)
)

print("\nSelected model:", best_model_name)


# ==================== FOUR-WEEK FORECAST ====================

predictions = best_model(values, horizon=4)

predictions = np.maximum(
    np.rint(predictions), 0
).astype(int)

future_weeks = np.arange(17, 21)

future_dates = pd.date_range(
    start="2026-11-23",
    periods=4,
    freq="7D"
)

forecast = pd.DataFrame({
    "week": future_weeks,
    "week_start": future_dates,
    "predicted_orders": predictions
})

forecast["week_end"] = (
    forecast["week_start"]
    + pd.Timedelta(days=6)
)

forecast["model"] = best_model_name


# ==================== UNIT ECONOMICS ASSUMPTIONS ====================

# Use the most recent four observed weeks
# to estimate future per-order economics.

recent = night[
    night["week"].between(13, 16)
]

aov = recent["gmv"].mean()

revenue_per_order = recent["net_revenue"].mean()

rider_cost_per_order = (
    recent["rider_cost_per_order"].mean()
)

packaging_cost = costs[
    "packaging_cost_per_order"
]

enabled_stores = int(
    stores["night_enabled"].sum()
)

store_cost_per_night = costs[
    "night_store_cost_per_store_per_night_inr"
]

weekly_fixed_cost = (
    enabled_stores * 7 * store_cost_per_night
)

variable_margin_per_order = (
    revenue_per_order
    - rider_cost_per_order
    - packaging_cost
)


# ==================== PROFITABILITY FORECAST ====================

forecast["predicted_gmv"] = (
    forecast["predicted_orders"] * aov
)

forecast["predicted_net_revenue"] = (
    forecast["predicted_orders"]
    * revenue_per_order
)

forecast["predicted_rider_cost"] = (
    forecast["predicted_orders"]
    * rider_cost_per_order
)

forecast["predicted_packaging_cost"] = (
    forecast["predicted_orders"]
    * packaging_cost
)

forecast["fixed_store_cost"] = weekly_fixed_cost

forecast["predicted_margin"] = (
    forecast["predicted_orders"]
    * variable_margin_per_order
    - weekly_fixed_cost
)

forecast["predicted_margin_per_order"] = (
    forecast["predicted_margin"]
    / forecast["predicted_orders"].replace(0, np.nan)
)


# ==================== DEMAND SCENARIOS ====================

# Sensitivity scenarios, not statistical
# prediction intervals.

forecast["low_demand_orders"] = np.rint(
    forecast["predicted_orders"] * 0.90
).astype(int)

forecast["high_demand_orders"] = np.rint(
    forecast["predicted_orders"] * 1.10
).astype(int)

forecast["low_demand_margin"] = (
    forecast["low_demand_orders"]
    * variable_margin_per_order
    - weekly_fixed_cost
)

forecast["high_demand_margin"] = (
    forecast["high_demand_orders"]
    * variable_margin_per_order
    - weekly_fixed_cost
)


# ==================== BREAK-EVEN ANALYSIS ====================

if variable_margin_per_order > 0:

    break_even_orders = int(
        np.ceil(
            weekly_fixed_cost
            / variable_margin_per_order
        )
    )

else:

    break_even_orders = None

forecast["break_even_orders"] = break_even_orders

print("\n========== FORECAST ASSUMPTIONS ==========")

print("Night-enabled stores:", enabled_stores)

print("Average order value:", round(aov, 2))

print(
    "Revenue per order:",
    round(revenue_per_order, 2)
)

print(
    "Variable margin per order:",
    round(variable_margin_per_order, 2)
)

print(
    "Weekly fixed store cost:",
    round(weekly_fixed_cost, 2)
)

print(
    "Weekly break-even orders:",
    break_even_orders
)


# ==================== FORECAST RESULTS ====================

print("\n========== FOUR-WEEK FORECAST ==========")

display_columns = [
    "week",
    "week_start",
    "week_end",
    "predicted_orders",
    "predicted_gmv",
    "predicted_margin",
    "predicted_margin_per_order",
    "break_even_orders"
]

print(
    forecast[display_columns]
    .round({
        "predicted_gmv": 2,
        "predicted_margin": 2,
        "predicted_margin_per_order": 2
    })
    .to_string(index=False)
)

print("\n========== FOUR-WEEK TOTALS ==========")

print(
    "Predicted night orders:",
    forecast["predicted_orders"].sum()
)

print(
    "Predicted GMV:",
    round(forecast["predicted_gmv"].sum(), 2)
)

print(
    "Predicted contribution margin:",
    round(forecast["predicted_margin"].sum(), 2)
)

print("\n========== SCENARIO ANALYSIS ==========")

print(
    forecast[[
        "week",
        "low_demand_orders",
        "predicted_orders",
        "high_demand_orders",
        "low_demand_margin",
        "predicted_margin",
        "high_demand_margin"
    ]].round(2).to_string(index=False)
)


# ==================== VALIDATION ====================

assert len(forecast) == 4

assert forecast["predicted_orders"].ge(0).all()

assert forecast["fixed_store_cost"].eq(
    weekly_fixed_cost
).all()

assert np.allclose(
    forecast["predicted_margin"],
    forecast["predicted_net_revenue"]
    - forecast["predicted_rider_cost"]
    - forecast["predicted_packaging_cost"]
    - forecast["fixed_store_cost"]
)


# ==================== SAVE OUTPUTS ====================

weekly.to_csv(
    REPORTS / "forecast_historical_weekly.csv",
    index=False
)

evaluation.to_csv(
    REPORTS / "forecast_model_evaluation.csv",
    index=False
)

backtest.to_csv(
    REPORTS / "forecast_backtest.csv",
    index=False
)

forecast.to_csv(
    REPORTS / "four_week_forecast.csv",
    index=False
)

assumptions = {
    "selected_model": best_model_name,
    "aov": float(aov),
    "revenue_per_order": float(revenue_per_order),
    "rider_cost_per_order": float(rider_cost_per_order),
    "packaging_cost_per_order": float(packaging_cost),
    "variable_margin_per_order": float(variable_margin_per_order),
    "night_enabled_stores": enabled_stores,
    "weekly_fixed_cost": float(weekly_fixed_cost),
    "break_even_orders": break_even_orders,
    "scenario_demand_change_pct": 10,
    "economics_reference_weeks": [13, 14, 15, 16],
    "backtest_horizon_weeks": 1,
    "forecast_horizon_weeks": 4
}

with open(
    REPORTS / "forecast_assumptions.json", "w"
) as file:

    json.dump(assumptions, file, indent=4)

print("\nForecasting completed successfully!")
