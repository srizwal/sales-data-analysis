"""
01_clean_data.py
----------------
Loads the raw sales file, cleans it step by step and saves:
  * data/processed/sales_clean.csv   (one flat table, used by Python + Excel)
  * data/processed/customers.csv, products.csv, orders.csv, order_items.csv
    (a star-schema style set of tables, used by MySQL + Power BI)
  * outputs/tables/data_quality_report.csv

Run:  python src/01_clean_data.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

RAW = Path("data/raw/sales_raw.csv")
OUT = Path("data/processed")
TABLES = Path("outputs/tables")
OUT.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------
# STEP 1: Load and inspect
# ------------------------------------------------------------------
df = pd.read_csv(RAW)
rows_raw = len(df)
print(f"Raw shape: {df.shape}")
print("\nMissing values BEFORE cleaning:")
missing_before = df.isna().sum()
print(missing_before[missing_before > 0])

# ------------------------------------------------------------------
# STEP 2: Remove exact duplicate rows
# ------------------------------------------------------------------
dupes = df.duplicated().sum()
df = df.drop_duplicates().reset_index(drop=True)
print(f"\nDuplicate rows removed: {dupes}")

# ------------------------------------------------------------------
# STEP 3: Fix text columns (extra spaces, UPPER/lower case)
# ------------------------------------------------------------------
for col in ["Region", "Segment", "Category", "Customer Name", "City"]:
    df[col] = df[col].str.strip()
for col in ["Region", "Segment", "Category"]:
    df[col] = df[col].str.title()          # 'west' / 'FURNITURE' -> 'West' / 'Furniture'

# ------------------------------------------------------------------
# STEP 4: Convert dates (three formats were mixed in the raw file)
# ------------------------------------------------------------------
def parse_date(text):
    """Try each known format until one works."""
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%m/%d/%Y"):
        try:
            return pd.to_datetime(text, format=fmt)
        except ValueError:
            continue
    return pd.NaT

df["Order Date"] = df["Order Date"].apply(parse_date)
print(f"Dates that could not be parsed: {df['Order Date'].isna().sum()}")

# ------------------------------------------------------------------
# STEP 5: Handle missing values
# ------------------------------------------------------------------
# 5a. Customer attributes: the same customer appears many times, so copy the
#     value from that customer's other rows.
for col in ["Region", "Segment", "City", "Customer Name"]:
    known = df.dropna(subset=[col]).groupby("Customer ID")[col].agg(lambda s: s.mode().iloc[0])
    df[col] = df[col].fillna(df["Customer ID"].map(known))
    df[col] = df[col].fillna("Unknown")      # customer never had a value

# 5b. Discount: a blank discount means no discount was given.
df["Discount"] = df["Discount"].fillna(0)

# 5c. Quantity: cannot be guessed safely -> recover from Sales if possible, else drop row.
price_after_discount = df["Unit Price"] * (1 - df["Discount"])
recovered = (df["Sales"] / price_after_discount).round()
df["Quantity"] = df["Quantity"].fillna(recovered)
before = len(df)
df = df.dropna(subset=["Quantity", "Order Date"])
print(f"Rows dropped (quantity unrecoverable): {before - len(df)}")
df["Quantity"] = df["Quantity"].astype(int)

# 5d. Sales and Profit: recalculate from price, cost, quantity and discount.
#     This fixes the blanks AND guarantees every row follows the same formula.
df["Sales"] = (df["Unit Price"] * df["Quantity"] * (1 - df["Discount"])).round(2)
df["Profit"] = (df["Sales"] - df["Unit Cost"] * df["Quantity"]).round(2)

# ------------------------------------------------------------------
# STEP 6: Feature engineering (new columns for analysis)
# ------------------------------------------------------------------
df["Year"] = df["Order Date"].dt.year
df["Month"] = df["Order Date"].dt.month
df["Month Name"] = df["Order Date"].dt.strftime("%b")
df["Year-Month"] = df["Order Date"].dt.strftime("%Y-%m")
df["Profit Margin %"] = np.where(df["Sales"] > 0, (df["Profit"] / df["Sales"] * 100).round(2), 0)

df = df.sort_values(["Order Date", "Order ID"]).reset_index(drop=True)
df.insert(0, "Order Line ID", np.arange(1, len(df) + 1))

# ------------------------------------------------------------------
# STEP 7: Final validation
# ------------------------------------------------------------------
assert df.isna().sum().sum() == 0, "There are still missing values!"
assert not df.duplicated(["Order ID", "Product ID"]).any(), "Duplicate order lines found"
print(f"\nClean shape: {df.shape}  |  Missing values left: {df.isna().sum().sum()}")

# ------------------------------------------------------------------
# STEP 8: Save the flat file and the relational tables
# ------------------------------------------------------------------
df.to_csv(OUT / "sales_clean.csv", index=False)

customers = df[["Customer ID", "Customer Name", "Segment", "Region", "City"]].drop_duplicates("Customer ID")
products = df[["Product ID", "Product Name", "Category", "Sub-Category", "Unit Cost", "Unit Price"]].drop_duplicates("Product ID")
orders = df[["Order ID", "Order Date", "Ship Mode", "Customer ID"]].drop_duplicates("Order ID")
order_items = df[["Order Line ID", "Order ID", "Product ID", "Quantity", "Discount", "Sales", "Profit"]]

for name, table in [("customers", customers), ("products", products), ("orders", orders), ("order_items", order_items)]:
    table.columns = [c.lower().replace(" ", "_").replace("-", "_") for c in table.columns]
    table.to_csv(OUT / f"{name}.csv", index=False)
    print(f"Saved {name}.csv  ({len(table):,} rows)")

report = pd.DataFrame({
    "metric": ["Raw rows", "Duplicate rows removed", "Rows dropped (unrecoverable)", "Clean rows",
               "Missing cells before", "Missing cells after"],
    "value": [rows_raw, dupes, before - len(df), len(df), int(missing_before.sum()), 0],
})
report.to_csv(TABLES / "data_quality_report.csv", index=False)
print("\n", report.to_string(index=False))
