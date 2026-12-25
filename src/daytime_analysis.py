from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"

# 1. Load datasets
orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

customers = pd.read_csv(RAW / "customers.csv")

experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

users = customers.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    validate="one_to_one"
)

# 2. Separate analysis periods
pre_day = orders[
    ~orders["since_launch"]
    & orders["hour_band"].eq("Day")
]

post_day = orders[
    orders["since_launch"]
    & orders["hour_band"].eq("Day")
]

post_night = orders[
    orders["since_launch"]
    & orders["hour_band"].eq("Night")
]

# 3. Aggregate customer-level metrics
def aggregate_metrics(data, prefix):

    return (
        data.groupby("customer_id")
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            margin=("contribution_margin", "sum")
        )
        .add_prefix(prefix + "_")
        .reset_index()
    )


for data, prefix in [
    (pre_day, "pre_day"),
    (post_day, "post_day"),
    (post_night, "post_night")
]:

    users = users.merge(
        aggregate_metrics(data, prefix),
        on="customer_id",
        how="left",
        validate="one_to_one"
    )

# 4. Include customers with zero orders
metric_columns = [
    column for column in users.columns
    if column.startswith(
        ("pre_day_", "post_day_", "post_night_")
    )
]

users[metric_columns] = (
    users[metric_columns].fillna(0)
)

# 5. Customer segmentation
users["customer_segment"] = np.where(
    users["post_night_orders"] > 0,
    "Night Adopters",
    "Non-Adopters"
)

# 6. Calculate behavioural changes
users["day_order_change"] = (
    users["post_day_orders"]
    - users["pre_day_orders"]
)

users["day_gmv_change"] = (
    users["post_day_gmv"]
    - users["pre_day_gmv"]
)

users["day_margin_change"] = (
    users["post_day_margin"]
    - users["pre_day_margin"]
)

users["post_total_orders"] = (
    users["post_day_orders"]
    + users["post_night_orders"]
)

users["total_order_change"] = (
    users["post_total_orders"]
    - users["pre_day_orders"]
)

users["post_total_margin"] = (
    users["post_day_margin"]
    + users["post_night_margin"]
)

# 7. Generate customer segment summary
summary = (
    users.groupby("customer_segment")
    .agg(
        customers=("customer_id", "count"),
        pre_day_orders=("pre_day_orders", "sum"),
        post_day_orders=("post_day_orders", "sum"),
        post_night_orders=("post_night_orders", "sum"),
        post_total_orders=("post_total_orders", "sum"),
        pre_day_gmv=("pre_day_gmv", "sum"),
        post_day_gmv=("post_day_gmv", "sum"),
        pre_day_margin=("pre_day_margin", "sum"),
        post_day_margin=("post_day_margin", "sum")
    )
    .reset_index()
)

summary["pre_day_orders_per_user"] = (
    summary["pre_day_orders"] / summary["customers"]
)

summary["post_day_orders_per_user"] = (
    summary["post_day_orders"] / summary["customers"]
)

summary["day_order_change_pct"] = (
    100 * (
        summary["post_day_orders"]
        - summary["pre_day_orders"]
    ) / summary["pre_day_orders"]
)

summary["total_order_change_pct"] = (
    100 * (
        summary["post_total_orders"]
        - summary["pre_day_orders"]
    ) / summary["pre_day_orders"]
)

print("\n========== CUSTOMER SEGMENT ANALYSIS ==========")

print(summary.round(4).to_string(index=False))

# 8. Overall daytime behaviour
print("\n========== OVERALL DAYTIME BEHAVIOUR ==========")

pre_orders = len(pre_day)
post_orders = len(post_day)

day_change_pct = (
    100 * (post_orders - pre_orders) / pre_orders
)

print("Pre-launch day orders:", pre_orders)
print("Post-launch day orders:", post_orders)
print("Post-launch night orders:", len(post_night))
print("Day order change (%):", round(day_change_pct, 4))

# 9. Compare randomized experiment groups
experiment_summary = (
    users.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        pre_day_orders_per_user=("pre_day_orders", "mean"),
        post_day_orders_per_user=("post_day_orders", "mean"),
        day_order_change_per_user=("day_order_change", "mean"),
        night_orders_per_user=("post_night_orders", "mean"),
        total_orders_per_user=("post_total_orders", "mean"),
        day_margin_per_user=("post_day_margin", "mean"),
        total_margin_per_user=("post_total_margin", "mean")
    )
    .reset_index()
)

print("\n========== EXPERIMENT DAYTIME BEHAVIOUR ==========")

print(
    experiment_summary.round(4).to_string(index=False)
)

# 10. Statistical comparisons
control = users[
    users["experiment_group"] == "control"
]

treatment = users[
    users["experiment_group"] == "free_delivery"
]


def compare_groups(column):

    a = treatment[column].to_numpy(dtype=float)
    b = control[column].to_numpy(dtype=float)

    test = stats.ttest_ind(
        a, b, equal_var=False
    )

    difference = a.mean() - b.mean()

    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)

    se = np.sqrt(va + vb)

    df = (va + vb) ** 2 / (
        va ** 2 / (len(a) - 1)
        + vb ** 2 / (len(b) - 1)
    )

    critical = stats.t.ppf(0.975, df)

    return {
        "metric": column,
        "control": b.mean(),
        "free_delivery": a.mean(),
        "difference": difference,
        "ci_lower": difference - critical * se,
        "ci_upper": difference + critical * se,
        "p_value": test.pvalue,
        "significant": test.pvalue < 0.05
    }


test_results = pd.DataFrame([
    compare_groups("day_order_change"),
    compare_groups("post_day_orders"),
    compare_groups("post_total_orders"),
    compare_groups("post_day_margin"),
    compare_groups("post_total_margin")
])

print("\n========== STATISTICAL TESTS ==========")

print(
    test_results.round(6).to_string(index=False)
)

# 11. Validate results
assert len(users) == 42000

assert users["pre_day_orders"].sum() == len(pre_day)

assert users["post_day_orders"].sum() == len(post_day)

assert users["post_night_orders"].sum() == len(post_night)

# 12. Save outputs
summary.to_csv(
    REPORTS / "daytime_customer_segments.csv",
    index=False
)

experiment_summary.to_csv(
    REPORTS / "daytime_experiment_summary.csv",
    index=False
)

test_results.to_csv(
    REPORTS / "daytime_statistical_tests.csv",
    index=False
)

users.to_parquet(
    PROCESSED / "daytime_customer_metrics.parquet",
    index=False
)

print("\nDaytime behaviour analysis completed successfully!")