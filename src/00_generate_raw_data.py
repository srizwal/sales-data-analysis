"""
00_generate_raw_data.py
-----------------------
Creates a realistic (but FICTIONAL) messy sales file: data/raw/sales_raw.csv

Why generate data? Real company data is private. This script builds a dataset that
behaves like a real retail export: duplicates, missing values, inconsistent text
and mixed date formats, so the cleaning step is a genuine exercise.

Run:  python src/00_generate_raw_data.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)          # fixed seed -> same data every run
RAW_PATH = Path("data/raw/sales_raw.csv")

# ---------- 1. Product catalogue (name, category, sub-category, unit cost, unit price) ----------
products = [
    # Technology (high margin)
    ("Smartphone X10", "Technology", "Phones", 310, 499), ("Smartphone Lite", "Technology", "Phones", 150, 249),
    ("Wireless Earbuds", "Technology", "Accessories", 28, 79), ("Bluetooth Speaker", "Technology", "Accessories", 22, 59),
    ("USB-C Hub", "Technology", "Accessories", 12, 39), ("Wireless Mouse", "Technology", "Accessories", 8, 25),
    ("Laptop Pro 14", "Technology", "Computers", 720, 999), ("Laptop Air 13", "Technology", "Computers", 540, 749),
    ("Tablet 10in", "Technology", "Computers", 190, 299), ("Laser Printer", "Technology", "Machines", 110, 189),
    ("Wi-Fi Router", "Technology", "Machines", 35, 79), ("Webcam HD", "Technology", "Accessories", 18, 49),
    # Furniture (low margin, discount sensitive)
    ("Executive Office Chair", "Furniture", "Chairs", 120, 189), ("Ergonomic Mesh Chair", "Furniture", "Chairs", 95, 149),
    ("Conference Table", "Furniture", "Tables", 330, 449), ("Standing Desk", "Furniture", "Tables", 210, 329),
    ("Folding Table", "Furniture", "Tables", 55, 79), ("Bookcase Oak", "Furniture", "Bookcases", 70, 119),
    ("Metal Shelving Unit", "Furniture", "Bookcases", 45, 79), ("Desk Lamp LED", "Furniture", "Furnishings", 9, 24),
    ("Wall Clock", "Furniture", "Furnishings", 6, 18), ("Floor Mat", "Furniture", "Furnishings", 14, 29),
    # Office Supplies (high volume, medium margin)
    ("A4 Copy Paper (Ream)", "Office Supplies", "Paper", 3, 7), ("Sticky Notes Pack", "Office Supplies", "Paper", 2, 6),
    ("Spiral Notebook", "Office Supplies", "Paper", 1.5, 4), ("Gel Pens (12 pk)", "Office Supplies", "Art", 3, 9),
    ("Permanent Markers", "Office Supplies", "Art", 4, 11), ("Stapler Heavy Duty", "Office Supplies", "Fasteners", 6, 16),
    ("Paper Clips (Box)", "Office Supplies", "Fasteners", 0.8, 3), ("Binder 3-Ring", "Office Supplies", "Binders", 2.5, 8),
    ("Binder Dividers", "Office Supplies", "Binders", 1.5, 5), ("Storage Box", "Office Supplies", "Storage", 7, 19),
    ("File Cabinet", "Office Supplies", "Storage", 60, 109), ("Label Maker", "Office Supplies", "Appliances", 18, 39),
    ("Shredder", "Office Supplies", "Appliances", 45, 89), ("Envelopes (100)", "Office Supplies", "Envelopes", 4, 12),
]
prod_df = pd.DataFrame(products, columns=["Product Name", "Category", "Sub-Category", "Unit Cost", "Unit Price"])
# Realistic retail margins: unit cost = price x cost ratio of the sub-category
cost_ratio = {"Phones": .82, "Accessories": .70, "Computers": .86, "Machines": .78, "Chairs": .84, "Tables": .88,
              "Bookcases": .80, "Furnishings": .70, "Paper": .72, "Art": .70, "Fasteners": .68, "Binders": .66,
              "Storage": .78, "Appliances": .80, "Envelopes": .68}
prod_df["Unit Cost"] = (prod_df["Unit Price"] * prod_df["Sub-Category"].map(cost_ratio)).round(2)
prod_df.insert(0, "Product ID", [f"P{1000 + i}" for i in range(len(prod_df))])
# popularity: cheap items are bought more often
pop = 1 / np.sqrt(prod_df["Unit Price"].values); pop = pop / pop.sum()

# ---------- 2. Customers ----------
regions = {"West": ["Los Angeles", "Seattle", "Denver"], "East": ["New York", "Boston", "Philadelphia"],
           "Central": ["Chicago", "Dallas", "Houston"], "South": ["Atlanta", "Miami", "Nashville"]}
region_names = list(regions)
n_cust = 450
cust = pd.DataFrame({
    "Customer ID": [f"C{2000 + i}" for i in range(n_cust)],
    "Customer Name": [f"Customer {i + 1:03d}" for i in range(n_cust)],
    "Segment": rng.choice(["Consumer", "Corporate", "Home Office"], n_cust, p=[0.5, 0.3, 0.2]),
    "Region": rng.choice(region_names, n_cust, p=[0.31, 0.29, 0.22, 0.18]),
})
cust["City"] = [rng.choice(regions[r]) for r in cust["Region"]]

# ---------- 3. Orders: dates with seasonality + yearly growth ----------
days = pd.date_range("2024-01-01", "2025-12-31")
season = {1: .8, 2: .75, 3: .9, 4: .95, 5: 1.0, 6: 1.0, 7: .95, 8: 1.0, 9: 1.15, 10: 1.1, 11: 1.45, 12: 1.6}
w = np.array([season[d.month] * (1 + 0.30 * i / len(days)) for i, d in enumerate(days)])
n_orders = 3300
order_dates = rng.choice(days, n_orders, p=w / w.sum())
order_ids = [f"ORD-{100000 + i}" for i in range(n_orders)]
order_cust = rng.integers(0, n_cust, n_orders)
ship_modes = rng.choice(["Standard", "Second Class", "First Class", "Same Day"], n_orders, p=[.6, .2, .15, .05])

rows = []
for i in range(n_orders):
    c = cust.iloc[order_cust[i]]
    for p_idx in rng.choice(len(prod_df), rng.choice([1, 2, 3, 4], p=[.45, .3, .17, .08]), replace=False, p=pop):
        p = prod_df.iloc[p_idx]
        # South region gets deeper discounts (hidden business story)
        probs = [.45, .2, .15, .1, .07, .03] if c["Region"] != "South" else [.25, .15, .2, .15, .15, .10]
        disc = rng.choice([0, .05, .10, .15, .20, .30], p=probs)
        qty = int(rng.integers(1, 4)) if p["Unit Price"] > 100 else int(rng.integers(1, 9))
        sales = round(p["Unit Price"] * qty * (1 - disc), 2)
        profit = round(sales - p["Unit Cost"] * qty, 2)
        rows.append([order_ids[i], pd.Timestamp(order_dates[i]), ship_modes[i], c["Customer ID"], c["Customer Name"],
                     c["Segment"], c["Region"], c["City"], p["Product ID"], p["Product Name"], p["Category"],
                     p["Sub-Category"], p["Unit Cost"], p["Unit Price"], qty, disc, sales, profit])
cols = ["Order ID", "Order Date", "Ship Mode", "Customer ID", "Customer Name", "Segment", "Region", "City",
        "Product ID", "Product Name", "Category", "Sub-Category", "Unit Cost", "Unit Price", "Quantity",
        "Discount", "Sales", "Profit"]
df = pd.DataFrame(rows, columns=cols)

# ---------- 4. Inject real-world mess ----------
n = len(df)
fmt = rng.choice(["iso", "dmy", "mdy"], n, p=[.8, .1, .1])           # mixed date formats
df["Order Date"] = [d.strftime("%Y-%m-%d") if f == "iso" else d.strftime("%d-%b-%Y") if f == "dmy"
                    else d.strftime("%m/%d/%Y") for d, f in zip(df["Order Date"], fmt)]
for col, frac in [("Region", .02), ("Segment", .015), ("Customer Name", .01), ("Discount", .02),
                  ("Quantity", .005), ("Sales", .015), ("Profit", .015), ("City", .01)]:
    df.loc[rng.random(n) < frac, col] = np.nan
mess = rng.random(n)
df.loc[mess < .05, "Region"] = df.loc[mess < .05, "Region"].str.lower()          # 'west'
pad = (mess > .05) & (mess < .08) & df["Region"].notna()
df.loc[pad, "Region"] = " " + df.loc[pad, "Region"] + " "                          # ' West '

df.loc[rng.random(n) < .04, "Category"] = df["Category"].str.upper()              # 'FURNITURE'
df.loc[rng.random(n) < .03, "Segment"] = df["Segment"].str.lower()
df = pd.concat([df, df.sample(int(n * 0.025), random_state=1)], ignore_index=True)  # exact duplicates
df = df.sample(frac=1, random_state=7).reset_index(drop=True)                     # shuffle

RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(RAW_PATH, index=False)
print(f"Saved {len(df):,} raw rows -> {RAW_PATH}")
