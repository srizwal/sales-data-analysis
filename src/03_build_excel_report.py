"""
03_build_excel_report.py
------------------------
Builds excel/Sales_Analysis_Report.xlsx from the cleaned data.
The summary sheets use LIVE Excel formulas (SUMIFS, SUM) that point to the
'Data' sheet, so the report updates if the data changes.

Run:  python src/03_build_excel_report.py
"""
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

df = pd.read_csv("data/processed/sales_clean.csv", parse_dates=["Order Date"])
Path("excel").mkdir(exist_ok=True)

FONT = "Arial"
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
HEAD_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=10)
BODY = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
TITLE = Font(name=FONT, size=16, bold=True, color="1F3864")
NOTE = Font(name=FONT, size=9, italic=True, color="595959")
thin = Side(style="thin", color="D9D9D9")
BORDER = Border(top=thin, bottom=thin, left=thin, right=thin)
MONEY, PCT, INT = '$#,##0;($#,##0);-', '0.0%', '#,##0'

wb = Workbook()

# ------------------------------------------------------------------ Data sheet
ws_data = wb.active
ws_data.title = "Data"
data_cols = ["Order ID", "Order Date", "Year", "Year-Month", "Region", "Segment", "Category",
             "Sub-Category", "Product Name", "Quantity", "Discount", "Sales", "Profit"]
export = df[data_cols].copy()
ws_data.append(data_cols + ["New Order Flag"])
for r in export.itertuples(index=False):
    ws_data.append([r[0], r[1].to_pydatetime(), *r[2:]])
N = len(export) + 1                                  # last data row
for row in range(2, N + 1):                          # flag = 1 on first line of every order
    ws_data[f"N{row}"] = f"=IF(A{row}<>A{row-1},1,0)"
for c in ws_data[1]:
    c.font, c.fill, c.alignment = HEAD_FONT, HEAD_FILL, Alignment(horizontal="center")
for col, fmt in {"B": "yyyy-mm-dd", "K": "0%", "L": '$#,##0.00', "M": '$#,##0.00'}.items():
    for row in range(2, N + 1):
        ws_data[f"{col}{row}"].number_format = fmt
for i, w in enumerate([13, 12, 7, 11, 10, 12, 16, 14, 24, 9, 9, 11, 11, 14], 1):
    ws_data.column_dimensions[get_column_letter(i)].width = w
ws_data.freeze_panes = "A2"
ws_data.auto_filter.ref = f"A1:N{N}"

# Short names for ranges on the Data sheet
def rng(col):
    return f"Data!${col}$2:${col}${N}"
SALES, PROFIT, QTY, FLAG = rng("L"), rng("M"), rng("J"), rng("N")
YM, YEAR, REGION, CAT, PROD = rng("D"), rng("C"), rng("E"), rng("G"), rng("I")


def style_header(ws, row, ncols, start=1):
    for c in range(start, start + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font, cell.fill, cell.alignment, cell.border = HEAD_FONT, HEAD_FILL, Alignment(horizontal="center", wrap_text=True), BORDER


def style_body(ws, first, last, ncols, formats):
    for r in range(first, last + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=r, column=c)
            cell.font, cell.border = BODY, BORDER
            if c - 1 < len(formats) and formats[c - 1]:
                cell.number_format = formats[c - 1]


# ------------------------------------------------------------------ Summary sheet
ws = wb.create_sheet("Summary", 0)
ws.sheet_view.showGridLines = False
ws["A1"], ws["A1"].font = "Sales Data Analysis | Executive Summary", TITLE
ws["A2"] = "Source: cleaned fictional retail data, Jan 2024 - Dec 2025. All figures are live formulas on the 'Data' sheet."
ws["A2"].font = NOTE
kpis = [("Total Revenue", f"=SUM({SALES})", MONEY), ("Total Profit", f"=SUM({PROFIT})", MONEY),
        ("Profit Margin", "=B5/B4", PCT), ("Total Orders", f"=SUM({FLAG})", INT),
        ("Units Sold", f"=SUM({QTY})", INT), ("Average Order Value", "=B4/B7", '$#,##0.00')]
ws["A3"], ws["B3"] = "KPI", "Value"
style_header(ws, 3, 2)
for i, (label, formula, fmt) in enumerate(kpis, start=4):
    ws[f"A{i}"], ws[f"B{i}"] = label, formula
    ws[f"B{i}"].number_format = fmt
style_body(ws, 4, 9, 2, [None, None])
for i, (_, _, fmt) in enumerate(kpis, start=4):
    ws[f"B{i}"].number_format = fmt
    ws[f"A{i}"].font = BOLD

ws["D3"], ws["E3"], ws["F3"], ws["G3"], ws["H3"] = "Year", "Revenue", "Profit", "Orders", "Revenue Growth"
style_header(ws, 3, 5, start=4)
for i, yr in enumerate([2024, 2025], start=4):
    ws[f"D{i}"] = yr
    ws[f"E{i}"] = f"=SUMIFS({SALES},{YEAR},D{i})"
    ws[f"F{i}"] = f"=SUMIFS({PROFIT},{YEAR},D{i})"
    ws[f"G{i}"] = f"=SUMIFS({FLAG},{YEAR},D{i})"
ws["H5"] = "=E5/E4-1"
for r in (4, 5):
    for c, fmt in zip("DEFGH", ["0", MONEY, MONEY, INT, PCT]):
        ws[f"{c}{r}"].font, ws[f"{c}{r}"].border, ws[f"{c}{r}"].number_format = BODY, BORDER, fmt
ws["H4"] = "n/a"; ws["H4"].font = BODY; ws["H4"].border = BORDER; ws["H4"].alignment = Alignment(horizontal="right")
for col, w in zip("ABCDEFGH", [24, 16, 3, 10, 14, 14, 10, 16]):
    ws.column_dimensions[col].width = w

# ------------------------------------------------------------------ Monthly sheet
wm = wb.create_sheet("Monthly Trend")
wm.append(["Year-Month", "Revenue", "Profit", "Orders", "Profit Margin"])
style_header(wm, 1, 5)
months = sorted(df["Year-Month"].unique())
for i, m in enumerate(months, start=2):
    wm[f"A{i}"] = m
    wm[f"B{i}"] = f"=SUMIFS({SALES},{YM},A{i})"
    wm[f"C{i}"] = f"=SUMIFS({PROFIT},{YM},A{i})"
    wm[f"D{i}"] = f"=SUMIFS({FLAG},{YM},A{i})"
    wm[f"E{i}"] = f"=IF(B{i}=0,0,C{i}/B{i})"
style_body(wm, 2, len(months) + 1, 5, [None, MONEY, MONEY, INT, PCT])
for c, w in zip("ABCDE", [13, 14, 14, 10, 14]):
    wm.column_dimensions[c].width = w
lc = LineChart()
lc.title, lc.height, lc.width = "Monthly Revenue and Profit", 9, 20
lc.add_data(Reference(wm, min_col=2, max_col=3, min_row=1, max_row=len(months) + 1), titles_from_data=True)
lc.set_categories(Reference(wm, min_col=1, min_row=2, max_row=len(months) + 1))
lc.y_axis.title, lc.y_axis.numFmt = "USD", '$#,##0'
lc.roundedCorners = False
lc.legend.overlay = False; lc.title.overlay = False; lc.y_axis.title.overlay = False
lc.x_axis.delete = False; lc.y_axis.delete = False
wm.add_chart(lc, "G2")

# ------------------------------------------------------------------ Category sheet
wc = wb.create_sheet("Category")
wc.append(["Category", "Revenue", "Profit", "Profit Margin", "Revenue Share", "Units Sold"])
style_header(wc, 1, 6)
cats = list(df.groupby("Category")["Sales"].sum().sort_values(ascending=False).index)
for i, c in enumerate(cats, start=2):
    wc[f"A{i}"] = c
    wc[f"B{i}"] = f"=SUMIFS({SALES},{CAT},A{i})"
    wc[f"C{i}"] = f"=SUMIFS({PROFIT},{CAT},A{i})"
    wc[f"D{i}"] = f"=IF(B{i}=0,0,C{i}/B{i})"
    wc[f"E{i}"] = f"=B{i}/SUM($B$2:$B${len(cats)+1})"
    wc[f"F{i}"] = f"=SUMIFS({QTY},{CAT},A{i})"
style_body(wc, 2, len(cats) + 1, 6, [None, MONEY, MONEY, PCT, PCT, INT])
for c, w in zip("ABCDEF", [18, 14, 14, 14, 14, 12]):
    wc.column_dimensions[c].width = w
bc = BarChart()
bc.type, bc.title, bc.height, bc.width = "col", "Revenue vs Profit by Category", 8, 14
bc.add_data(Reference(wc, min_col=2, max_col=3, min_row=1, max_row=len(cats) + 1), titles_from_data=True)
bc.set_categories(Reference(wc, min_col=1, min_row=2, max_row=len(cats) + 1))
bc.y_axis.numFmt = '$#,##0'
bc.roundedCorners = False
bc.legend.overlay = False; bc.title.overlay = False
bc.x_axis.delete = False; bc.y_axis.delete = False
wc.add_chart(bc, "H2")

# ------------------------------------------------------------------ Region sheet
wr = wb.create_sheet("Region")
wr.append(["Region", "Revenue", "Profit", "Profit Margin", "Orders"])
style_header(wr, 1, 5)
regs = list(df[df["Region"] != "Unknown"].groupby("Region")["Sales"].sum().sort_values(ascending=False).index)
for i, r in enumerate(regs, start=2):
    wr[f"A{i}"] = r
    wr[f"B{i}"] = f"=SUMIFS({SALES},{REGION},A{i})"
    wr[f"C{i}"] = f"=SUMIFS({PROFIT},{REGION},A{i})"
    wr[f"D{i}"] = f"=IF(B{i}=0,0,C{i}/B{i})"
    wr[f"E{i}"] = f"=SUMIFS({FLAG},{REGION},A{i})"
style_body(wr, 2, len(regs) + 1, 5, [None, MONEY, MONEY, PCT, INT])
wr[f"A{len(regs)+3}"] = "Rows with an 'Unknown' region (customer never had a region on file) are excluded here."
wr[f"A{len(regs)+3}"].font = NOTE
for c, w in zip("ABCDE", [14, 14, 14, 14, 10]):
    wr.column_dimensions[c].width = w
br = BarChart()
br.type, br.title, br.height, br.width = "bar", "Revenue by Region", 8, 14
br.add_data(Reference(wr, min_col=2, min_row=1, max_row=len(regs) + 1), titles_from_data=True)
br.set_categories(Reference(wr, min_col=1, min_row=2, max_row=len(regs) + 1))
br.y_axis.numFmt = '$#,##0'
br.roundedCorners = False
br.legend.overlay = False; br.title.overlay = False
br.x_axis.delete = False; br.y_axis.delete = False
wr.add_chart(br, "G2")

# ------------------------------------------------------------------ Top 10 sheet
wt = wb.create_sheet("Top 10 Products")
wt.append(["Rank", "Product", "Revenue", "Profit", "Profit Margin", "Units Sold"])
style_header(wt, 1, 6)
top = df.groupby("Product Name")["Sales"].sum().sort_values(ascending=False).head(10).index
for i, p in enumerate(top, start=2):
    wt[f"A{i}"], wt[f"B{i}"] = i - 1, p
    wt[f"C{i}"] = f"=SUMIFS({SALES},{PROD},B{i})"
    wt[f"D{i}"] = f"=SUMIFS({PROFIT},{PROD},B{i})"
    wt[f"E{i}"] = f"=IF(C{i}=0,0,D{i}/C{i})"
    wt[f"F{i}"] = f"=SUMIFS({QTY},{PROD},B{i})"
style_body(wt, 2, 11, 6, ["0", None, MONEY, MONEY, PCT, INT])
wt["A13"] = "Note: the ranking (product names) was set in Python by revenue; the figures beside each name are live formulas."
wt["A13"].font = NOTE
for c, w in zip("ABCDEF", [7, 26, 14, 14, 14, 12]):
    wt.column_dimensions[c].width = w
bt = BarChart()
bt.type, bt.title, bt.height, bt.width = "bar", "Top 10 Products by Revenue", 9, 16
bt.add_data(Reference(wt, min_col=3, min_row=1, max_row=11), titles_from_data=True)
bt.set_categories(Reference(wt, min_col=2, min_row=2, max_row=11))
bt.y_axis.numFmt = '$#,##0'
bt.x_axis.scaling.orientation = "maxMin"
bt.roundedCorners = False
bt.legend.overlay = False; bt.title.overlay = False
bt.x_axis.delete = False; bt.y_axis.delete = False
wt.add_chart(bt, "H2")

wb.save("excel/Sales_Analysis_Report.xlsx")
print("Saved excel/Sales_Analysis_Report.xlsx")
