"""
02_analysis.py
--------------
Exploratory analysis of the cleaned sales data using Pandas and NumPy.
Every result is printed AND saved to outputs/tables/ so it can be reused in
Excel, the README or Power BI.

Run:  python src/02_analysis.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

pd.options.display.float_format = "{:,.2f}".format
pd.options.display.width = 140
TABLES = Path("outputs/tables")
df = pd.read_csv("data/processed/sales_clean.csv", parse_dates=["Order Date"])


def show(title, table, filename):
    """Print a table with a heading and save it as CSV."""
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
    print(table.to_string())
    table.to_csv(TABLES / filename)


# ------------------------------------------------------------------
# 1. Headline KPIs
# ------------------------------------------------------------------
kpis = pd.Series({
    "Total Revenue": df["Sales"].sum(),
    "Total Profit": df["Profit"].sum(),
    "Profit Margin %": df["Profit"].sum() / df["Sales"].sum() * 100,
    "Total Orders": df["Order ID"].nunique(),
    "Units Sold": df["Quantity"].sum(),
    "Unique Customers": df["Customer ID"].nunique(),
    "Average Order Value": df["Sales"].sum() / df["Order ID"].nunique(),
    "Average Discount %": df["Discount"].mean() * 100,
}, name="Value")
show("1. HEADLINE KPIs", kpis.to_frame(), "kpis.csv")

# Year over year
yearly = df.groupby("Year").agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"),
                                Orders=("Order ID", "nunique"))
yearly["Revenue Growth %"] = yearly["Revenue"].pct_change() * 100
show("1b. YEAR OVER YEAR", yearly, "yearly_summary.csv")

# ------------------------------------------------------------------
# 2. Top 10 selling products (by revenue, with units and profit)
# ------------------------------------------------------------------
top10 = (df.groupby(["Product Name", "Category"])
           .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum"))
           .sort_values("Revenue", ascending=False).head(10))
top10["Margin %"] = top10["Profit"] / top10["Revenue"] * 100
show("2. TOP 10 PRODUCTS BY REVENUE", top10, "top10_products.csv")

top10_units = df.groupby("Product Name")["Quantity"].sum().sort_values(ascending=False).head(10)
show("2b. TOP 10 PRODUCTS BY UNITS SOLD", top10_units.to_frame(), "top10_products_units.csv")

# ------------------------------------------------------------------
# 3. Monthly sales trend
# ------------------------------------------------------------------
monthly = df.groupby("Year-Month").agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"),
                                       Orders=("Order ID", "nunique"))
monthly["MoM Growth %"] = monthly["Revenue"].pct_change() * 100
show("3. MONTHLY TREND", monthly, "monthly_trend.csv")

# Seasonality: average revenue for each calendar month across both years
seasonality = df.groupby(["Month", "Month Name"])["Sales"].sum().groupby(level=0).sum()
seasonality = (seasonality / seasonality.mean()).round(2).rename("Seasonality Index (1.00 = average month)")
show("3b. SEASONALITY INDEX", seasonality.to_frame(), "seasonality_index.csv")

# ------------------------------------------------------------------
# 4. Category and sub-category performance
# ------------------------------------------------------------------
cat = df.groupby("Category").agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"),
                                 Units=("Quantity", "sum"), Avg_Discount=("Discount", "mean"))
cat["Margin %"] = cat["Profit"] / cat["Revenue"] * 100
cat["Revenue Share %"] = cat["Revenue"] / cat["Revenue"].sum() * 100
cat["Avg_Discount"] = cat["Avg_Discount"] * 100
show("4. CATEGORY PERFORMANCE", cat.sort_values("Revenue", ascending=False), "category_performance.csv")

sub = df.groupby(["Category", "Sub-Category"]).agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
sub["Margin %"] = sub["Profit"] / sub["Revenue"] * 100
show("4b. SUB-CATEGORY PERFORMANCE", sub.sort_values("Profit"), "subcategory_performance.csv")

# ------------------------------------------------------------------
# 5. Regional performance
# ------------------------------------------------------------------
region = df[df["Region"] != "Unknown"].groupby("Region").agg(
    Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"),
    Customers=("Customer ID", "nunique"), Avg_Discount=("Discount", "mean"))
region["Margin %"] = region["Profit"] / region["Revenue"] * 100
region["Avg_Discount"] = region["Avg_Discount"] * 100
show("5. REGIONAL PERFORMANCE", region.sort_values("Revenue", ascending=False), "region_performance.csv")

region_cat = df[df["Region"] != "Unknown"].pivot_table(index="Region", columns="Category",
                                                       values="Profit", aggfunc="sum")
show("5b. PROFIT BY REGION x CATEGORY", region_cat, "region_category_profit.csv")

# ------------------------------------------------------------------
# 6. Extra insights
# ------------------------------------------------------------------
# 6a. Discount bands vs profitability
bands = pd.cut(df["Discount"], bins=[-0.01, 0, 0.10, 0.20, 0.30],
               labels=["No discount", "1-10%", "11-20%", "21-30%"])
disc = df.groupby(bands, observed=True).agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"),
                                            Lines=("Order ID", "count"))
disc["Margin %"] = disc["Profit"] / disc["Revenue"] * 100
show("6a. DISCOUNT BAND vs MARGIN", disc, "discount_vs_margin.csv")

# 6b. Loss-making products (negative total profit)
by_prod = df.groupby("Product Name").agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
losers = by_prod[by_prod["Profit"] < 0].sort_values("Profit")
show("6b. LOSS-MAKING PRODUCTS", losers, "loss_making_products.csv")

# 6c. Customer segments
seg = df[df["Segment"] != "Unknown"].groupby("Segment").agg(
    Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Customers=("Customer ID", "nunique"))
seg["Revenue per Customer"] = seg["Revenue"] / seg["Customers"]
show("6c. SEGMENT PERFORMANCE", seg, "segment_performance.csv")

# 6d. Pareto: what share of revenue comes from the top 20% of customers?
cust_rev = df.groupby("Customer ID")["Sales"].sum().sort_values(ascending=False)
top20 = int(np.ceil(len(cust_rev) * 0.2))
share = cust_rev.head(top20).sum() / cust_rev.sum() * 100
print(f"\n6d. Top 20% of customers ({top20}) generate {share:.1f}% of revenue")

# 6e. Weekend vs weekday
df["Is Weekend"] = df["Order Date"].dt.dayofweek >= 5
print("\n6e. Share of revenue on weekends: "
      f"{df.loc[df['Is Weekend'], 'Sales'].sum() / df['Sales'].sum() * 100:.1f}%")
