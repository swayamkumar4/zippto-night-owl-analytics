from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"

# 1. Load datasets
orders = pd.read_parquet(
    PROCESSED / "cleaned_orders.parquet"
)

stores = pd.read_csv(RAW / "stores.csv")

rider_cost = pd.read_csv(
    RAW / "cost_rider_by_hour.csv"
)

with open(RAW / "cost_sheet.json") as file:
    costs = json.load(file)

gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]
night_cost = costs["night_store_cost_per_store_per_night_inr"]

# 2. Merge hourly rider costs
orders = orders.merge(
    rider_cost,
    on="hour",
    how="left",
    validate="many_to_one"
)

assert orders["rider_cost_per_order"].notna().all()

# 3. Calculate revenue and variable costs
orders["net_revenue"] = (
    gross_margin * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = packaging_cost

orders["variable_cost"] = (
    orders["rider_cost_per_order"]
    + orders["packaging_cost"]
)

orders["margin_before_store_cost"] = (
    orders["net_revenue"] - orders["variable_cost"]
)

# 4. Filter post-launch night orders
night_orders = orders[
    orders["since_launch"]
    & orders["hour_band"].eq("Night")
].copy()

# 5. Identify night-enabled stores
enabled_stores = stores[
    stores["night_enabled"]
][["store_id", "city"]].copy()

assert night_orders["store_id"].isin(
    enabled_stores["store_id"]
).all()

# 6. Generate all 56 operating nights
dates = pd.DataFrame({
    "order_date": pd.date_range(
        start="2026-09-28",
        end="2026-11-22",
        freq="D"
    )
})

# Include every store-night, even with zero orders
store_nights = enabled_stores.merge(
    dates,
    how="cross"
)

# 7. Count orders per store-night
night_counts = (
    night_orders.groupby(
        ["store_id", "order_date"]
    )
    .size()
    .reset_index(name="night_order_count")
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left",
    validate="one_to_one"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

# 8. Calculate fixed store costs
store_nights["night_store_cost"] = night_cost

store_nights["allocated_cost_per_order"] = (
    night_cost
    / store_nights["night_order_count"].replace(0, np.nan)
).fillna(0)

store_nights["unallocated_store_cost"] = np.where(
    store_nights["night_order_count"] == 0,
    night_cost,
    0
)

store_nights["week"] = (
    (store_nights["order_date"]
     - pd.Timestamp("2026-08-03")).dt.days // 7
) + 1

# 9. Allocate store costs to night orders
orders = orders.merge(
    store_nights[
        [
            "store_id",
            "order_date",
            "allocated_cost_per_order"
        ]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

orders["allocated_store_cost"] = np.where(
    orders["since_launch"]
    & orders["hour_band"].eq("Night"),
    orders["allocated_cost_per_order"].fillna(0),
    0
)

orders = orders.drop(
    columns=["allocated_cost_per_order"]
)

# 10. Order-level contribution margin
orders["contribution_margin"] = (
    orders["margin_before_store_cost"]
    - orders["allocated_store_cost"]
)

# 11. Validate total fixed cost allocation
total_fixed_cost = store_nights["night_store_cost"].sum()

allocated_cost = orders["allocated_store_cost"].sum()

unallocated_cost = (
    store_nights["unallocated_store_cost"].sum()
)

assert np.isclose(
    allocated_cost + unallocated_cost,
    total_fixed_cost
)

assert store_nights["night_order_count"].sum() == len(night_orders)

# 12. Filter post-launch orders
launch = orders[orders["since_launch"]].copy()


# 13. Function to summarize profitability
def summarize(group_columns):

    summary = (
        launch.groupby(group_columns)
        .agg(
            order_count=("order_id", "count"),
            gmv=("gmv", "sum"),
            refunds=("refund_amount", "sum"),
            net_gmv=("net_gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            allocated_store_cost=("allocated_store_cost", "sum"),
            margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    # Add zero-order store-night costs
    if "city" in group_columns:

        empty_costs = (
            store_nights.groupby("city")[
                "unallocated_store_cost"
            ]
            .sum()
            .reset_index()
        )

        empty_costs["hour_band"] = "Night"

    else:

        empty_costs = pd.DataFrame({
            "hour_band": ["Night"],
            "unallocated_store_cost": [unallocated_cost]
        })

    summary = summary.merge(
        empty_costs,
        on=group_columns,
        how="left"
    )

    summary["unallocated_store_cost"] = (
        summary["unallocated_store_cost"].fillna(0)
    )

    summary["total_store_cost"] = (
        summary["allocated_store_cost"]
        + summary["unallocated_store_cost"]
    )

    summary["total_contribution_margin"] = (
        summary["margin"]
        - summary["unallocated_store_cost"]
    )

    summary["margin_per_order"] = (
        summary["total_contribution_margin"]
        / summary["order_count"]
    )

    summary["aov"] = (
        summary["gmv"] / summary["order_count"]
    )

    return summary


# 14. Generate profitability summaries
band_summary = summarize(["hour_band"])

city_summary = summarize(
    ["city", "hour_band"]
)

# 15. Save analytical datasets
orders.to_parquet(
    PROCESSED / "orders_with_economics.parquet",
    index=False
)

store_nights.to_parquet(
    PROCESSED / "store_nights.parquet",
    index=False
)

band_summary.to_csv(
    REPORTS / "unit_economics_by_band.csv",
    index=False
)

city_summary.to_csv(
    REPORTS / "unit_economics_by_city.csv",
    index=False
)

# 16. Display results
print("\n========== NIGHT STORE COSTS ==========")

print("Night-enabled stores:", len(enabled_stores))
print("Operating nights:", len(dates))
print("Total store-nights:", len(store_nights))

print(
    "Zero-order store-nights:",
    (store_nights["night_order_count"] == 0).sum()
)

print("Total fixed cost:", round(total_fixed_cost, 2))
print("Allocated cost:", round(allocated_cost, 2))
print("Unallocated cost:", round(unallocated_cost, 2))

print("\n========== NIGHT VS DAY ECONOMICS ==========")

print(band_summary.round(2).to_string(index=False))

print("\n========== CITY-WISE ECONOMICS ==========")

print(city_summary.round(2).to_string(index=False))

# 17. Identify worst-performing night city
worst_city = (
    city_summary[
        city_summary["hour_band"] == "Night"
    ]
    .sort_values("margin_per_order")
    .iloc[0]
)

print("\n========== WORST NIGHT CITY ==========")

print("City:", worst_city["city"])

print(
    "Margin per night order:",
    round(worst_city["margin_per_order"], 2)
)

print("\nUnit economics completed successfully!")