from pathlib import Path
import pandas as pd
import json

# Dataset directory
DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# Load datasets
orders = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")
experiment = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
rider_cost = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")

with open(DATA_DIR / "cost_sheet.json") as file:
    cost_sheet = json.load(file)

datasets = {
    "Orders": orders,
    "Customers": customers,
    "Stores": stores,
    "Riders": riders,
    "Experiment": experiment,
    "Rider Cost": rider_cost
}

# Inspect each dataset
for name, df in datasets.items():
    print("\n" + "=" * 60)
    print(name.upper())
    print("=" * 60)

    print("Rows:", df.shape[0])
    print("Columns:", df.shape[1])

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Rows:")
    print(df.duplicated().sum())

    print("\nFirst 5 Rows:")
    print(df.head())

# Inspect order-specific issues
print("\n========== ORDER QUALITY CHECKS ==========")

print("\nCity Values:")
print(orders["city"].value_counts(dropna=False))

print("\nOrder Status:")
print(orders["status"].value_counts(dropna=False))

print("\nTest Order Values:")
print(orders["is_test"].value_counts(dropna=False))

print("\nSource Systems:")
print(orders["source_system"].value_counts(dropna=False))

print("\nDuplicate Order IDs:")
print(orders["order_id"].duplicated().sum())

print("\nNegative GMV Rows:")
print((orders["gmv"] < 0).sum())

print("\nTimestamp Samples:")
print(orders["created_at"].sample(15, random_state=42).to_string(index=False))

print("\n========== COST SHEET ==========")
print(json.dumps(cost_sheet, indent=4))