from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv")

audit = []


def record(issue, count, fix):
    audit.append({
        "issue": issue,
        "rows_affected": int(count),
        "fix": fix
    })


# 1. Raw row count
record("Raw rows", len(orders), "Original dataset")

# 2. Count UTC timestamps before cleaning
utc_mask = orders["created_at"].str.endswith("Z")

record(
    "UTC timestamps",
    utc_mask.sum(),
    "Convert UTC to IST"
)

# 3. Remove exact duplicates
exact_duplicates = orders.duplicated().sum()

orders = orders.drop_duplicates().copy()

record(
    "Exact duplicates",
    exact_duplicates,
    "Removed identical rows"
)

# 4. Standardize city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

original_city = orders["city"].copy()

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

record(
    "City spellings",
    (original_city != orders["city"]).sum(),
    "Standardized city names"
)

assert orders["city"].notna().all()

# 5. Convert timestamps to IST
utc_mask = orders["created_at"].str.endswith("Z")

orders["created_at_ist"] = pd.NaT

orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

orders.loc[~utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"]
    )
)

assert orders["created_at_ist"].notna().all()

# 6. Remove remaining duplicate order IDs
remaining_duplicates = (
    orders["order_id"].duplicated().sum()
)

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

record(
    "Additional duplicate order IDs",
    remaining_duplicates,
    "Retained one row per order ID"
)

record(
    "Total duplicates removed",
    exact_duplicates + remaining_duplicates,
    "Exact and cross-system duplicates"
)

# 7. Remove test orders
record(
    "Test orders",
    orders["is_test"].sum(),
    "Excluded test transactions"
)

orders = orders[~orders["is_test"]].copy()

# 8. Handle missing promo codes
record(
    "Missing promo codes",
    orders["promo_code"].isna().sum(),
    "Replaced with NO_PROMO"
)

orders["promo_code"] = (
    orders["promo_code"].fillna("NO_PROMO")
)

# 9. Separate refunds
refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

refunds["refund_amount"] = -refunds["gmv"]

record(
    "Refund rows",
    len(refunds),
    "Linked to original orders"
)

refund_summary = (
    refunds.groupby("original_order_id")["refund_amount"]
    .sum()
    .reset_index()
)

# 10. Exclude cancelled orders
record(
    "Cancelled orders",
    (orders["status"] == "CANCELLED").sum(),
    "Excluded from delivered-order analysis"
)

# 11. Retain delivered orders
delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

# Check unmatched refunds
unmatched_refunds = (
    ~refunds["original_order_id"].isin(delivered["order_id"])
).sum()

record(
    "Unmatched refund rows",
    unmatched_refunds,
    "Excluded from delivered-order metrics"
)

# 12. Merge refund amounts
delivered = delivered.merge(
    refund_summary,
    left_on="order_id",
    right_on="original_order_id",
    how="left",
    validate="one_to_one"
)

delivered["refund_amount"] = (
    delivered["refund_amount"].fillna(0)
)

delivered = delivered.drop(
    columns=["original_order_id"]
)

# 13. Calculate net GMV
delivered["net_gmv"] = (
    delivered["gmv"] - delivered["refund_amount"]
)

# 14. Create time-related columns
delivered["hour"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["order_date"] = (
    delivered["created_at_ist"].dt.normalize()
)

delivered["hour_band"] = "Day"

delivered.loc[
    delivered["hour"] < 4,
    "hour_band"
] = "Night"

launch_date = pd.Timestamp("2026-09-28")

delivered["since_launch"] = (
    delivered["created_at_ist"] >= launch_date
)

start_date = pd.Timestamp("2026-08-03")

delivered["week"] = (
    (delivered["order_date"] - start_date).dt.days // 7
) + 1

# 15. Calculate on-time delivery
assert delivered["delivered_minutes"].notna().all()

delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

# 16. Merge experiment assignment
experiment = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

delivered = delivered.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# 17. Final validation
assert delivered["order_id"].is_unique
assert not delivered["is_test"].any()
assert delivered["status"].eq("DELIVERED").all()
assert delivered["gmv"].gt(0).all()
assert delivered["experiment_group"].notna().all()

record(
    "Cleaned delivered orders",
    len(delivered),
    "Final analytical dataset"
)

# 18. Save cleaned data
delivered.to_parquet(
    PROCESSED / "cleaned_orders.parquet",
    index=False
)

refunds.to_parquet(
    PROCESSED / "refunds.parquet",
    index=False
)

audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    REPORTS / "data_quality_audit.csv",
    index=False
)

# Display results
print("\n========== DATA QUALITY AUDIT ==========\n")
print(audit_df.to_string(index=False))

print("\n========== FINAL VALIDATION ==========")

print("Cleaned delivered orders:", len(delivered))
print("Duplicate IDs:", delivered["order_id"].duplicated().sum())
print("Test orders:", delivered["is_test"].sum())
print("Missing timestamps:", delivered["created_at_ist"].isna().sum())

print("\nCity distribution:")
print(delivered["city"].value_counts())

print("\nHour band distribution:")
print(delivered["hour_band"].value_counts())

print("\nData cleaning completed successfully!")