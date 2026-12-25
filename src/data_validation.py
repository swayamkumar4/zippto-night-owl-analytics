from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

raw = pd.read_csv(ROOT / "data/raw/orders.csv")

cleaned = pd.read_parquet(
    ROOT / "data/processed/cleaned_orders.parquet"
)

# Check duplicate order consistency
duplicates = raw[
    raw["order_id"].duplicated(keep=False)
]

columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

conflicts = (
    duplicates.groupby("order_id")[columns]
    .nunique(dropna=False)
    .gt(1)
    .sum()
)

print("\n========== DUPLICATE CONSISTENCY ==========")
print(conflicts)

# Validate refunds
print("\n========== REFUND VALIDATION ==========")

print("Orders with refunds:",
      (cleaned["refund_amount"] > 0).sum())

print("Total refunded GMV:",
      round(cleaned["refund_amount"].sum(), 2))

print("Refunds exceeding GMV:",
      (cleaned["refund_amount"] > cleaned["gmv"]).sum())

print("Negative net GMV:",
      (cleaned["net_gmv"] < 0).sum())

# Validate dates
print("\n========== DATE VALIDATION ==========")

print("First order:", cleaned["created_at_ist"].min())
print("Last order:", cleaned["created_at_ist"].max())

print("\nOrders by week:")
print(cleaned["week"].value_counts().sort_index())

# Validate launch period
launch = cleaned[cleaned["since_launch"]]

print("\n========== SINCE LAUNCH ==========")

print("Total orders:", len(launch))

print("\nOrders by hour band:")
print(launch["hour_band"].value_counts())

print("\nOrders by experiment group:")
print(launch["experiment_group"].value_counts())

# Check night-enabled stores
stores = pd.read_csv(ROOT / "data/raw/stores.csv")

print("\n========== NIGHT-ENABLED STORES ==========")

print(
    stores.groupby("city")["night_enabled"].sum()
)

print("\nTotal night-enabled stores:",
      stores["night_enabled"].sum())