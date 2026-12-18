# Power BI Dashboard Build Guide

Time needed: about 45-60 minutes. Tool: **Power BI Desktop** (free, Windows).
The finished file should be saved as `powerbi/Sales_Dashboard.pbix`, then screenshots go in `docs/images/`.

> A `.pbix` file can only be created inside Power BI Desktop, so this guide, the DAX measures
> (`measures.dax`) and the theme (`theme.json`) give you everything needed to build it exactly.

## Step 1: Load the data
**Option A (simplest): CSV files.** Home > Get data > Text/CSV, then load all four from `data/processed/`:
`customers.csv`, `products.csv`, `orders.csv`, `order_items.csv`.

**Option B (shows SQL skills): MySQL.** Get data > MySQL database > server `localhost`, database `sales_analysis`,
then select the four tables (install the MySQL Connector/NET first if Power BI asks for it).

In **Power Query** (Transform data) check the types: `order_date` = Date, `sales`/`profit`/`unit_price`/`unit_cost` = Fixed decimal,
`discount` = Decimal, `quantity` = Whole number. Then Close & Apply.

## Step 2: Build the data model
1. Create the `Date` table with the DAX in `measures.dax`, mark it as a date table, and sort `Month Name` by `Month Number`.
2. Model view, create these relationships (all one-to-many, single direction, arrow pointing at the "many" side):

| From (one) | To (many) |
|---|---|
| `Date[Date]` | `orders[order_date]` |
| `customers[customer_id]` | `orders[customer_id]` |
| `orders[order_id]` | `order_items[order_id]` |
| `products[product_id]` | `order_items[product_id]` |

```
 customers ──┐
             ├──► orders ──► order_items ◄── products
 Date ───────┘
```

3. Paste all measures from `measures.dax` (View > Themes > Browse for themes > `theme.json` for the colours).
4. Hide the key columns (`*_id`) from Report view so users only see business fields.

## Step 3: Page 1, "Executive Overview"
Canvas 16:9. Layout from top to bottom:

| Row | Visual | Fields |
|---|---|---|
| Top-left | Slicers (dropdown): **Year**, **Region**, **Category**, **Segment** | `Date[Year]`, `customers[region]`, `products[category]`, `customers[segment]` |
| Row 1 | 5 **Card** visuals | `Total Revenue`, `Total Profit`, `Profit Margin %`, `Total Orders`, `Avg Order Value` |
| Row 2 left (wide) | **Line and clustered column chart**: columns = revenue, line = profit | X: `Date[Year-Month]`; Y: `Total Revenue`; Line: `Total Profit` |
| Row 2 right | **Donut chart** | Legend: `products[category]`; Values: `Total Revenue` |
| Row 3 left | **Bar chart**: Top 10 products | Y: `products[product_name]`; X: `Total Revenue`; Filters pane: Top N = 10 by `Total Revenue` |
| Row 3 right | **Clustered bar** (or filled map) by region | Y: `customers[region]`; X: `Total Revenue`, `Total Profit` |

Formatting tips: turn on card **reference labels** with `Revenue YoY %`; use conditional formatting on the margin card
(red below 10%, green above 15%); give every visual a clear title; align everything with the grid.

## Step 4: Page 2, "Product & Profit Deep Dive"
| Visual | Setup | Question it answers |
|---|---|---|
| **Matrix** | Rows: `category` > `sub_category` > `product_name`; Values: `Total Revenue`, `Total Profit`, `Profit Margin %` (conditional-format the margin with data bars or a red-yellow-green scale) | Which products make or lose money? |
| **Scatter chart** | X: `Total Revenue`; Y: `Profit Margin %`; Details: `product_name`; Colour: `category` | High-revenue, low-margin products |
| **Column chart** | X: discount band (create a column with `SWITCH`) ; Y: `Profit Margin %` | Does discounting destroy profit? |
| **Line chart** | X: `Month Name`; Legend: `Year`; Y: `Total Revenue` | Seasonality year over year |

## Step 5: Interactivity (what makes it "interactive")
* Slicers filter every visual; cross-filtering works by clicking any bar or donut slice.
* Add a **drill-through** page: right-click a product, then drill to a page showing that product's monthly trend and top regions.
* Add **bookmarks** with buttons: "Revenue view" and "Profit view".
* Add a custom **tooltip page** showing margin % when you hover over a product.
* Use the `Selected Region Title` measure as a dynamic title.

## Step 6: Publish and document
1. Save as `powerbi/Sales_Dashboard.pbix`.
2. Take screenshots (File > Export > or Windows + Shift + S) of both pages and save to `docs/images/` as
   `dashboard_overview.png` and `dashboard_products.png`. The README already links to those names.
3. Optional: Home > Publish to Power BI service, and add the public link to the README.

## Quick data check: numbers your dashboard should show (all years, no filters)
| Measure | Expected value |
|---|---|
| Total Revenue | $862,596 |
| Total Profit | $130,812 |
| Profit Margin % | 15.2% |
| Total Orders | 3,299 |
| Avg Order Value | $261.47 |

If your cards match these, the model and relationships are correct.
