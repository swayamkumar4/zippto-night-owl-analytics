from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.proportion import confint_proportions_2indep
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"

# 1. Load datasets
orders = pd.read_parquet(
    PROCESSED / "orders_with_economics.parquet"
)

experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

customers = pd.read_csv(RAW / "customers.csv")

users = experiment.merge(
    customers,
    on="customer_id",
    validate="one_to_one"
)

assert users["customer_id"].is_unique

CONTROL = "control"
TREATMENT = "free_delivery"

# 2. Randomization checks
print("\n========== RANDOMIZATION CHECK ==========")

group_counts = users["experiment_group"].value_counts()

srm = stats.chisquare(
    [
        group_counts[CONTROL],
        group_counts[TREATMENT]
    ]
)

print(group_counts)

print("Sample ratio mismatch p-value:",
      round(srm.pvalue, 6))

city_balance = pd.crosstab(
    users["city"],
    users["experiment_group"]
)

city_test = stats.chi2_contingency(city_balance)

print("\nCity balance:")
print(city_balance)

print("City balance p-value:",
      round(city_test.pvalue, 6))

# 3. Pre-launch ordering behaviour
pre_launch = orders[~orders["since_launch"]]

pre_counts = (
    pre_launch.groupby("customer_id")
    .size()
    .rename("pre_launch_orders")
)

users = users.merge(
    pre_counts,
    on="customer_id",
    how="left"
)

users["pre_launch_orders"] = (
    users["pre_launch_orders"].fillna(0)
)

# 4. Filter post-launch night orders
night = orders[
    orders["since_launch"]
    & orders["hour_band"].eq("Night")
].copy()

# 5. Aggregate metrics at customer level
user_metrics = (
    night.groupby("customer_id")
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_margin=("contribution_margin", "sum"),
        variable_margin=("margin_before_store_cost", "sum"),
        delivery_fees=("delivery_fee", "sum")
    )
    .reset_index()
)

users = users.merge(
    user_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

metric_columns = [
    "night_orders",
    "night_gmv",
    "night_margin",
    "variable_margin",
    "delivery_fees"
]

users[metric_columns] = (
    users[metric_columns].fillna(0)
)

users["converted"] = (
    users["night_orders"] > 0
).astype(int)

control = users[
    users["experiment_group"] == CONTROL
]

treatment = users[
    users["experiment_group"] == TREATMENT
]

# 6. Pre-launch balance test
pre_test = stats.ttest_ind(
    treatment["pre_launch_orders"],
    control["pre_launch_orders"],
    equal_var=False
)

print("\n========== PRE-LAUNCH BALANCE ==========")

print("Control mean orders:",
      control["pre_launch_orders"].mean())

print("Treatment mean orders:",
      treatment["pre_launch_orders"].mean())

print("Pre-launch balance p-value:",
      round(pre_test.pvalue, 6))

# 7. Experiment summary
summary = (
    users.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        converted_users=("converted", "sum"),
        night_orders=("night_orders", "sum"),
        gmv=("night_gmv", "sum"),
        total_margin=("night_margin", "sum"),
        variable_margin=("variable_margin", "sum"),
        delivery_fees=("delivery_fees", "sum")
    )
    .reset_index()
)

summary["conversion_pct"] = (
    100 * summary["converted_users"]
    / summary["assigned_users"]
)

summary["orders_per_user"] = (
    summary["night_orders"]
    / summary["assigned_users"]
)

summary["aov"] = (
    summary["gmv"] / summary["night_orders"]
)

summary["margin_per_order"] = (
    summary["total_margin"] / summary["night_orders"]
)

summary["margin_per_user"] = (
    summary["total_margin"] / summary["assigned_users"]
)

summary["variable_margin_per_user"] = (
    summary["variable_margin"] / summary["assigned_users"]
)

print("\n========== EXPERIMENT SUMMARY ==========")
print(summary.round(4).to_string(index=False))

# 8. Conversion significance test
successes = [
    treatment["converted"].sum(),
    control["converted"].sum()
]

sample_sizes = [
    len(treatment),
    len(control)
]

z_stat, conversion_p = proportions_ztest(
    successes,
    sample_sizes
)

conversion_ci = confint_proportions_2indep(
    successes[0],
    sample_sizes[0],
    successes[1],
    sample_sizes[1],
    method="newcomb",
    compare="diff"
)

conversion_difference = (
    treatment["converted"].mean()
    - control["converted"].mean()
)

results = [{
    "metric": "Conversion (percentage points)",
    "control": control["converted"].mean() * 100,
    "treatment": treatment["converted"].mean() * 100,
    "difference": conversion_difference * 100,
    "ci_lower": conversion_ci[0] * 100,
    "ci_upper": conversion_ci[1] * 100,
    "p_value": conversion_p,
    "method": "Two-proportion Z-test"
}]

# 9. Welch's t-test with confidence interval
def compare_means(column, label):

    a = treatment[column].to_numpy(dtype=float)
    b = control[column].to_numpy(dtype=float)

    test = stats.ttest_ind(
        a,
        b,
        equal_var=False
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
        "metric": label,
        "control": b.mean(),
        "treatment": a.mean(),
        "difference": difference,
        "ci_lower": difference - critical * se,
        "ci_upper": difference + critical * se,
        "p_value": test.pvalue,
        "method": "Welch t-test"
    }


results.append(
    compare_means(
        "night_orders",
        "Night orders per assigned user"
    )
)

results.append(
    compare_means(
        "night_margin",
        "Allocated margin per assigned user"
    )
)

results.append(
    compare_means(
        "variable_margin",
        "Margin before store cost per assigned user"
    )
)

# 10. Customer-level bootstrap for AOV
rng = np.random.default_rng(42)

a = treatment[
    ["night_gmv", "night_orders"]
].to_numpy()

b = control[
    ["night_gmv", "night_orders"]
].to_numpy()

aov_treatment = a[:, 0].sum() / a[:, 1].sum()
aov_control = b[:, 0].sum() / b[:, 1].sum()

aov_difference = aov_treatment - aov_control

bootstrap_differences = []

for _ in range(2000):

    sample_a = a[
        rng.integers(0, len(a), len(a))
    ]

    sample_b = b[
        rng.integers(0, len(b), len(b))
    ]

    sample_aov_a = (
        sample_a[:, 0].sum()
        / sample_a[:, 1].sum()
    )

    sample_aov_b = (
        sample_b[:, 0].sum()
        / sample_b[:, 1].sum()
    )

    bootstrap_differences.append(
        sample_aov_a - sample_aov_b
    )

bootstrap_differences = np.array(
    bootstrap_differences
)

aov_ci = np.percentile(
    bootstrap_differences,
    [2.5, 97.5]
)

# Approximate two-sided centered bootstrap test
aov_p = (
    1 + np.sum(
        np.abs(
            bootstrap_differences - aov_difference
        ) >= abs(aov_difference)
    )
) / (len(bootstrap_differences) + 1)

results.append({
    "metric": "Average order value",
    "control": aov_control,
    "treatment": aov_treatment,
    "difference": aov_difference,
    "ci_lower": aov_ci[0],
    "ci_upper": aov_ci[1],
    "p_value": aov_p,
    "method": "Customer bootstrap (2000 samples)"
})

# 11. Statistical results
test_results = pd.DataFrame(results)

test_results["significant_at_5pct"] = (
    test_results["p_value"] < 0.05
)

print("\n========== STATISTICAL TESTS ==========")

print(
    test_results.round(6).to_string(index=False)
)

# 12. Weekly novelty effect
weekly_counts = (
    night.groupby(["customer_id", "week"])
    .size()
    .reset_index(name="night_orders")
)

weeks = pd.DataFrame({
    "week": range(9, 17)
})

weekly_users = users[
    ["customer_id", "experiment_group"]
].merge(weeks, how="cross")

weekly_users = weekly_users.merge(
    weekly_counts,
    on=["customer_id", "week"],
    how="left"
)

weekly_users["night_orders"] = (
    weekly_users["night_orders"].fillna(0)
)

weekly = (
    weekly_users.groupby(
        ["week", "experiment_group"]
    )["night_orders"]
    .mean()
    .unstack()
    .reset_index()
)

weekly["launch_week"] = weekly["week"] - 8

weekly["lift_pct"] = (
    100 * (
        weekly[TREATMENT] - weekly[CONTROL]
    ) / weekly[CONTROL]
)

print("\n========== WEEKLY NOVELTY EFFECT ==========")
print(weekly.round(6).to_string(index=False))

# 13. Test whether treatment effect changes over time
weekly_users["treatment"] = (
    weekly_users["experiment_group"] == TREATMENT
).astype(int)

weekly_users["week_index"] = (
    weekly_users["week"] - 9
)

novelty_model = smf.ols(
    "night_orders ~ treatment * week_index",
    data=weekly_users
).fit(
    cov_type="cluster",
    cov_kwds={
        "groups": weekly_users["customer_id"]
    }
)

interaction = "treatment:week_index"

print("\n========== NOVELTY TREND TEST ==========")

print("Weekly treatment-effect trend:",
      novelty_model.params[interaction])

print("Trend p-value:",
      novelty_model.pvalues[interaction])

print("Trend 95% confidence interval:")

print(
    novelty_model.conf_int().loc[interaction]
)

# 14. Save outputs
summary.to_csv(
    REPORTS / "experiment_summary.csv",
    index=False
)

test_results.to_csv(
    REPORTS / "experiment_statistical_tests.csv",
    index=False
)

weekly.to_csv(
    REPORTS / "experiment_weekly_lift.csv",
    index=False
)

city_balance.to_csv(
    REPORTS / "experiment_city_balance.csv"
)

users.to_parquet(
    PROCESSED / "experiment_user_metrics.parquet",
    index=False
)

with open(
    REPORTS / "experiment_novelty_model.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write(novelty_model.summary().as_text())

print("\nExperiment analysis completed successfully!")