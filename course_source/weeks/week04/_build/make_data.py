import sys, hashlib, warnings
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
warnings.filterwarnings("ignore")
raw, out = sys.argv[1], sys.argv[2]
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF"); green = Font(name=F, color="008000")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF")

def header(ws, row, names, widths=None):
    for j, h in enumerate(names, start=1):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(j, 11)
    ws.row_dimensions[row].height = 30

g = pd.read_excel(f"{raw}/gw_2025.xlsx", sheet_name="Monthly"); g = g[g.yyyymm >= 192601].reset_index(drop=True)
a = pd.read_excel(f"{raw}/gw_2025.xlsx", sheet_name="Annual"); a = a[a.yyyy >= 1926].reset_index(drop=True)
mcols = ["yyyymm", "price", "d12", "e12", "ret", "Rfree", "b/m", "tbl", "lty", "ltr", "AAA", "BAA", "corpr", "infl", "ntis", "svar"]
acols = ["yyyy", "price", "d12", "e12", "ret", "Rfree", "b/m", "tbl", "lty"]
wb = Workbook(); ws0 = wb.active; ws0.title = "README"

# GW_Monthly (data)
wm = wb.create_sheet("GW_Monthly")
wm["A1"] = "REAL DATA. Goyal, Welch and Zafirov (2024) data file, monthly, January 1926 to December 2025 (columns as in the source; decimals, not percent)."; wm["A1"].font = grey
header(wm, 2, mcols)
for i, r in g[mcols].iterrows():
    for j, c in enumerate(mcols, start=1):
        v = r[c]; cell = wm.cell(row=3 + i, column=j, value=None if pd.isna(v) else (int(v) if c == "yyyymm" else float(v))); cell.font = norm
        if c != "yyyymm": cell.number_format = "0.000000"
wm.freeze_panes = "B3"; NM = len(g); lastm = 2 + NM

# GW_Annual (data)
wa = wb.create_sheet("GW_Annual")
wa["A1"] = "REAL DATA. Goyal, Welch and Zafirov (2024) data file, annual, 1926 to 2025. price is the December index level; d12 and e12 are calendar-year sums."; wa["A1"].font = grey
header(wa, 2, acols)
for i, r in a[acols].iterrows():
    for j, c in enumerate(acols, start=1):
        v = r[c]; cell = wa.cell(row=3 + i, column=j, value=None if pd.isna(v) else (int(v) if c == "yyyy" else float(v))); cell.font = norm
        if c != "yyyy": cell.number_format = "0.000000"
wa.freeze_panes = "B3"; NA = len(a)

# Predictors_Monthly (formulas)
wp = wb.create_sheet("Predictors_Monthly")
wp["A1"] = "Predictors built by formula from GW_Monthly (green = link to another sheet). ep_prem is the log equity premium ln(1+ret) - ln(1+Rfree) of the same month. infl is lagged one extra month because CPI is released with a delay."; wp["A1"].font = grey
pnames = ["yyyymm", "ep_prem", "dp", "dy", "ep", "de", "bm", "tbl", "lty", "ltr", "tms", "dfy", "dfr", "infl", "ntis", "svar"]
header(wp, 2, pnames)
G = "GW_Monthly!"
for k in range(NM):
    r = 3 + k; p = r - 1
    f = {
        "yyyymm": f"={G}A{r}",
        "ep_prem": f"=LN(1+{G}E{r})-LN(1+{G}F{r})",
        "dp": f"=LN({G}C{r})-LN({G}B{r})",
        "dy": (f"=LN({G}C{r})-LN({G}B{p})" if k > 0 else None),
        "ep": f"=LN({G}D{r})-LN({G}B{r})",
        "de": f"=LN({G}C{r})-LN({G}D{r})",
        "bm": f"={G}G{r}", "tbl": f"={G}H{r}", "lty": f"={G}I{r}", "ltr": f"={G}J{r}",
        "tms": f"={G}I{r}-{G}H{r}", "dfy": f"={G}L{r}-{G}K{r}", "dfr": f"={G}M{r}-{G}J{r}",
        "infl": (f"={G}N{p}" if k > 0 else None),
        "ntis": f'=IF({G}O{r}="","",{G}O{r})', "svar": f"={G}P{r}",
    }
    for j, c in enumerate(pnames, start=1):
        cell = wp.cell(row=r, column=j, value=f[c]); cell.font = green
        if c != "yyyymm": cell.number_format = "0.000000"
wp.freeze_panes = "B3"

# OOS_Lab_Annual (formulas)
wl = wb.create_sheet("OOS_Lab_Annual")
wl["A1"] = "Out-of-sample forecasting by formula: the annual log equity premium predicted by the log dividend-price ratio, expanding window"; wl["A1"].font = title
wl["A2"] = "Row t: dp measured at the end of year t; y = log equity premium of year t+1. The forecast made at the end of year t uses only pairs (dp_s, y_s+1) with s+1 <= t. Forecasts start once 20 pairs exist."; wl["A2"].font = grey
lab = ["Year t (forecast made at end)", "dp(t)", "y(t+1)", "Slope (data to t)", "Intercept (data to t)", "Model forecast", "Historical mean (to t)",
       "Squared error, model", "Squared error, mean", "Cumulative SSE(mean) - SSE(model)"]
header(wl, 4, lab, {1: 14})
GA = "GW_Annual!"
first_fc = 5 + 20
for k in range(NA - 1):          # years 1926..2024
    r = 5 + k; ar = 3 + k; an = ar + 1
    wl.cell(row=r, column=1, value=f"={GA}A{ar}").font = green
    wl.cell(row=r, column=2, value=f"=LN({GA}C{ar})-LN({GA}B{ar})").font = green
    wl.cell(row=r, column=3, value=f"=LN(1+{GA}E{an})-LN(1+{GA}F{an})").font = green
    if r >= first_fc:
        wl.cell(row=r, column=4, value=f"=SLOPE(C$5:C{r-1},B$5:B{r-1})")
        wl.cell(row=r, column=5, value=f"=INTERCEPT(C$5:C{r-1},B$5:B{r-1})")
        wl.cell(row=r, column=6, value=f"=E{r}+D{r}*B{r}")
        wl.cell(row=r, column=7, value=f"=AVERAGE(C$5:C{r-1})")
        wl.cell(row=r, column=8, value=f"=(C{r}-F{r})^2")
        wl.cell(row=r, column=9, value=f"=(C{r}-G{r})^2")
        wl.cell(row=r, column=10, value=(f"=I{r}-H{r}" if r == first_fc else f"=J{r-1}+I{r}-H{r}"))
    for j in range(2, 11):
        wl.cell(row=r, column=j).number_format = "0.0000"
        if j > 3: wl.cell(row=r, column=j).font = norm
lastl = 5 + NA - 2
s = 4
summ = [("First forecast origin (year)", f"=A{first_fc}", "0"), ("Number of forecasts", f"=COUNT(F{first_fc}:F{lastl})", "0"),
        ("R2 out of sample = 1 - SSE(model)/SSE(mean)", f"=1-SUM(H{first_fc}:H{lastl})/SUM(I{first_fc}:I{lastl})", "0.0000"),
        ("Full-sample slope (in sample)", f"=SLOPE(C5:C{lastl},B5:B{lastl})", "0.0000"),
        ("Full-sample R2 (in sample)", f"=RSQ(C5:C{lastl},B5:B{lastl})", "0.0000"),
        ("Autocorrelation of dp (in sample)", f"=CORREL(B5:B{lastl-1},B6:B{lastl})", "0.000")]
wl["L4"] = "Summary"; wl["M4"] = "Value"
for c in ("L4", "M4"): wl[c].font = hdr_font; wl[c].fill = hdr_fill
for i, (l, f, fm) in enumerate(summ):
    wl.cell(row=5 + i, column=12, value=l).font = norm
    c = wl.cell(row=5 + i, column=13, value=f); c.number_format = fm; c.font = norm
wl.column_dimensions["L"].width = 44; wl.column_dimensions["M"].width = 12
wl.freeze_panes = "B5"

sha = hashlib.sha256(open(f"{raw}/gw_2025.xlsx", "rb").read()).hexdigest()
lines = [("Week 4 dataset: return predictability", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Source", bold),
 ("Amit Goyal's data page (https://sites.google.com/view/agoyal145), file 'All data up to 2025 (includes data from GW (2008) and GWZ (2024) in one file)', downloaded 18 December 2026.", norm),
 ("Cite: Welch and Goyal (2008), Review of Financial Studies 21(4), 1455-1508; Goyal, Welch and Zafirov (2024), Review of Financial Studies 37(11), 3490-3557.", norm),
 (f"SHA-256 of the downloaded file: {sha}", Font(name="Courier New", size=9)), ("", norm),
 ("Variables (all in decimals)", bold),
 ("price: S&P 500 index level; d12, e12: 12-month sums of dividends and earnings; ret: CRSP S&P 500 return with dividends; Rfree: risk-free return; b/m: Dow Jones book-to-market;", norm),
 ("tbl: 3-month T-bill yield; lty: long-term government bond yield; ltr: long-term government bond return; AAA, BAA: Moody's corporate bond yields; corpr: corporate bond return;", norm),
 ("infl: CPI inflation; ntis: net equity expansion; svar: sum of squared daily S&P 500 returns in the month. See Welch and Goyal (2008, Section 1) for full definitions.", norm), ("", norm),
 ("Sheets", bold),
 (f"GW_Monthly ({NM} rows) and GW_Annual ({NA} rows): the source data, unchanged.", norm),
 ("Predictors_Monthly: the fourteen predictors of Welch and Goyal (2008) and the log equity premium, built by formula from GW_Monthly.", norm),
 ("OOS_Lab_Annual: an expanding-window out-of-sample forecast of the annual equity premium with the dividend-price ratio, entirely by formula, including the out-of-sample R2.", norm)]
for i, (t, f) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = f
ws0.column_dimensions["A"].width = 170
wb._sheets = [wb[n] for n in ["README", "OOS_Lab_Annual", "Predictors_Monthly", "GW_Monthly", "GW_Annual"]]
wb.save(out); print("saved", NM, NA)
