"""Builds week07_data.xlsx from the clean CSV files written by prep_data.py.
Usage: python make_data.py RAW_DIR OUT.xlsx"""
import sys, os, hashlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
from openpyxl.chart import BarChart, Reference

raw, out = sys.argv[1], sys.argv[2]
C = os.path.join(raw, "clean")
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF"); yellow = PatternFill("solid", fgColor="FFFF00")
rd = lambda k: pd.read_csv(os.path.join(C, f"{k}.csv"))

def header(ws, row, names, width=9, start_col=1):
    for j, h in enumerate(names, start=start_col):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[L(j)].width = width

def write_block(ws, df, row0, col0, fmt=None):
    vals = df.to_numpy()
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            if pd.isna(v):
                continue
            c = ws.cell(row=row0 + i, column=col0 + j, value=int(v) if j == 0 and col0 == 1 else float(v))
            if fmt and j > 0:
                c.number_format = fmt

wb = Workbook(); ws0 = wb.active; ws0.title = "README"

# Deciles sheet, January 1927 onward (both sorts available)
D = rd("bm_vw").merge(rd("bm_ew"), on="yyyymm", suffixes=("_bmvw", "_bmew")).merge(rd("mom_vw"), on="yyyymm").merge(rd("mom_ew"), on="yyyymm", suffixes=("_momvw", "_momew"))
D = D[D.yyyymm >= 192701].reset_index(drop=True)
wd = wb.create_sheet("Deciles")
wd["A1"] = "REAL DATA. Monthly returns (%) of decile portfolios sorted on book-to-market (BE/ME, formed each June, NYSE breakpoints) and on prior return (months -12 to -2, formed monthly, NYSE breakpoints). Source: French library, CRSP vintage October 2026."; wd["A1"].font = grey
groups = [("BM VW", "bmvw"), ("BM EW", "bmew"), ("Mom VW", "momvw"), ("Mom EW", "momew")]
names = ["yyyymm"] + [f"{g} D{i}" for g, _ in groups for i in range(1, 11)] + [f"{g} H-L" for g, _ in groups]
header(wd, 3, names, 8)
write_block(wd, D[["yyyymm"] + [f"D{i}_{s}" for _, s in groups for i in range(1, 11)]], 4, 1)
nD = len(D); lastD = 3 + nD
for g in range(4):
    lo, hi = 2 + 10 * g, 11 + 10 * g; col = 42 + g
    for r in range(4, lastD + 1):
        wd.cell(row=r, column=col, value=f"={L(hi)}{r}-{L(lo)}{r}").number_format = "0.00"
wd.freeze_panes = "B4"

# Sorts_Lab
ws = wb.create_sheet("Sorts_Lab", 1)
ws["A1"] = "Decile sorts: mean returns and the high-minus-low spread over a chosen period"; ws["A1"].font = title
ws["A2"] = "Yellow cells (blue text) are inputs (yyyymm). All statistics are formulas on the Deciles sheet."; ws["A2"].font = grey
for r, lab, v in [(4, "First month (yyyymm)", 196307), (5, "Last month (yyyymm)", 202610)]:
    ws.cell(row=r, column=1, value=lab); c = ws.cell(row=r, column=2, value=v); c.font = blue; c.fill = yellow
rngY = f"Deciles!$A$4:$A${lastD}"
cond = f"(Deciles!$A$4:$A${lastD}>=$B$4)*(Deciles!$A$4:$A${lastD}<=$B$5)"
header(ws, 7, ["High minus low", "Mean (% per month)", "Std. dev.", "Months", "t statistic", "Annualised Sharpe ratio"], 16)
ws.column_dimensions["A"].width = 30
for k, (g, _) in enumerate(groups):
    r = 8 + k; colL = L(42 + k); rngX = f"Deciles!${colL}$4:${colL}${lastD}"
    ws.cell(row=r, column=1, value=f"{g}: D10 - D1")
    ws.cell(row=r, column=2, value=f'=AVERAGEIFS({rngX},{rngY},">="&$B$4,{rngY},"<="&$B$5)').number_format = "0.000"
    ws.cell(row=r, column=4, value=f'=COUNTIFS({rngY},">="&$B$4,{rngY},"<="&$B$5)').number_format = "0"
    ws.cell(row=r, column=3, value=f"=SQRT(SUMPRODUCT({cond}*({rngX}-B{r})^2)/(D{r}-1))").number_format = "0.000"
    ws.cell(row=r, column=5, value=f"=B{r}/(C{r}/SQRT(D{r}))").number_format = "0.00"
    ws.cell(row=r, column=6, value=f"=B{r}/C{r}*SQRT(12)").number_format = "0.00"
header(ws, 14, ["Mean return by decile (% per month)"] + [f"D{i}" for i in range(1, 11)], 9)
ws.column_dimensions["A"].width = 34
for k, (g, _) in enumerate(groups):
    r = 15 + k; ws.cell(row=r, column=1, value=g)
    for i in range(10):
        colL = L(2 + 10 * k + i); rngX = f"Deciles!${colL}$4:${colL}${lastD}"
        ws.cell(row=r, column=2 + i, value=f'=AVERAGEIFS({rngX},{rngY},">="&$B$4,{rngY},"<="&$B$5)').number_format = "0.00"
ch = BarChart(); ch.type = "col"; ch.title = "Mean monthly return by decile, value-weighted"; ch.y_axis.title = "% per month"
ch.add_data(Reference(ws, min_col=1, max_col=11, min_row=15, max_row=15), from_rows=True, titles_from_data=True)
ch.add_data(Reference(ws, min_col=1, max_col=11, min_row=17, max_row=17), from_rows=True, titles_from_data=True)
ch.set_categories(Reference(ws, min_col=2, max_col=11, min_row=14, max_row=14))
ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False; ch.x_axis.delete = False; ch.y_axis.delete = False
ch.height = 7.5; ch.width = 18; ws.add_chart(ch, "A21")

# SBM25 data and FM_Lab (July 1963 onward); market cap lagged one month
START = 196307
def panel(tag, char_key, lag_me=True):
    ret = rd(f"{tag}_ret"); me = rd(f"{tag}_me"); ch_ = rd(f"{tag}_{char_key}")
    cols = list(ret.columns[1:])
    me_l = me.copy(); me_l[cols] = me[cols].shift(1) if lag_me else me[cols]
    keep = ret.yyyymm >= START
    return ret[keep].reset_index(drop=True), ch_[keep].reset_index(drop=True), me_l[keep].reset_index(drop=True), cols

for tag, char_key, sheet, cname, note in [("sbm25", "bm", "SBM25", "BE/ME", "25 portfolios formed on size and book-to-market (5x5, June, NYSE breakpoints)"),
                                         ("smom25", "prior", "SMOM25", "prior return (%)", "25 portfolios formed on size and prior return (months -12 to -2; 5x5, monthly, NYSE breakpoints)"),
                                         ("sbm100", "bm", "SBM100", "BE/ME", "100 portfolios formed on size and book-to-market (10x10, June, NYSE breakpoints)")]:
    ret, chv, mel, cols = panel(tag, char_key)
    w = wb.create_sheet(sheet)
    w["A1"] = f"REAL DATA. {note}, July 1963 to October 2026. Block 1: value-weighted monthly returns (%). Block 2: value-weighted average {cname} of the portfolio. Block 3: average market cap ($ million) at the end of the previous month. Blank = no firms. Source: French library."; w["A1"].font = grey
    n = len(cols)
    header(w, 3, ["yyyymm"] + [f"R {c}" for c in cols] + [f"X {c}" for c in cols] + [f"ME {c}" for c in cols], 8)
    write_block(w, ret, 4, 1); write_block(w, chv.iloc[:, 1:], 4, 2 + n); write_block(w, mel.iloc[:, 1:], 4, 2 + 2 * n)
    w.freeze_panes = "B4"
nM = len(ret)

wf = wb.create_sheet("FM_Lab", 2)
wf["A1"] = "Fama-MacBeth by formula: one cross-sectional regression per month across the 25 size-B/M portfolios"; wf["A1"].font = title
wf["A2"] = "Columns AB-AC: monthly slopes of the portfolio return on ln(BE/ME) and on ln(ME), each in a univariate regression (Excel SLOPE across the 25 portfolios of the row). Yellow cells select the period."; wf["A2"].font = grey
for r, lab, v in [(4, "First month (yyyymm)", 196307), (5, "Last month (yyyymm)", 202610)]:
    wf.cell(row=r, column=1, value=lab); c = wf.cell(row=r, column=2, value=v); c.font = blue; c.fill = yellow
H = 12; R0 = H + 1; R1 = H + nM
header(wf, 7, ["Fama-MacBeth estimate", "Mean slope", "Std. dev. of slopes", "Months", "FM t statistic"], 16)
wf.column_dimensions["A"].width = 30
rY = f"$A${R0}:$A${R1}"
for k, (lab, col) in enumerate([("ln(BE/ME), univariate", "BY"), ("ln(ME), univariate", "BZ")]):
    r = 8 + k; rX = f"${col}${R0}:${col}${R1}"
    wf.cell(row=r, column=1, value=lab)
    wf.cell(row=r, column=2, value=f'=AVERAGEIFS({rX},{rY},">="&$B$4,{rY},"<="&$B$5)').number_format = "0.000"
    wf.cell(row=r, column=4, value=f'=COUNTIFS({rY},">="&$B$4,{rY},"<="&$B$5)').number_format = "0"
    wf.cell(row=r, column=3, value=f"=SQRT(SUMPRODUCT(({rY}>=$B$4)*({rY}<=$B$5)*({rX}-B{r})^2)/(D{r}-1))").number_format = "0.000"
    wf.cell(row=r, column=5, value=f"=B{r}/(C{r}/SQRT(D{r}))").number_format = "0.00"
header(wf, H, ["yyyymm"] + [f"R{i}" for i in range(1, 26)] + [f"lnBM{i}" for i in range(1, 26)] + [f"lnME{i}" for i in range(1, 26)] + ["slope lnBM", "slope lnME"], 7)
for i in range(nM):
    r = R0 + i; src = 4 + i
    wf.cell(row=r, column=1, value=f"=SBM25!A{src}")
    for j in range(25):
        wf.cell(row=r, column=2 + j, value=f"=SBM25!{L(2 + j)}{src}")
        wf.cell(row=r, column=27 + j, value=f"=LN(SBM25!{L(27 + j)}{src})").number_format = "0.000"
        wf.cell(row=r, column=52 + j, value=f"=LN(SBM25!{L(52 + j)}{src})").number_format = "0.000"
    wf.cell(row=r, column=77, value=f"=SLOPE(B{r}:Z{r},AA{r}:AY{r})").number_format = "0.000"
    wf.cell(row=r, column=78, value=f"=SLOPE(B{r}:Z{r},AZ{r}:BX{r})").number_format = "0.000"
wf.freeze_panes = wf.cell(row=R0, column=2)

# Firms sheet
wn = wb.create_sheet("Firms")
wn["A1"] = "REAL DATA. Number of firms and average firm size ($ million) in each decile portfolio. Source: French library."; wn["A1"].font = grey
Fm = rd("bm_n").merge(rd("bm_size"), on="yyyymm", suffixes=("_bmn", "_bms")).merge(rd("mom_n"), on="yyyymm").merge(rd("mom_size"), on="yyyymm", suffixes=("_momn", "_moms"))
Fm = Fm[Fm.yyyymm >= 192701]
header(wn, 3, ["yyyymm"] + [f"{g} D{i}" for g in ["BM firms", "BM size", "Mom firms", "Mom size"] for i in range(1, 11)], 9)
write_block(wn, Fm[["yyyymm"] + [f"D{i}_{s}" for s in ["bmn", "bms", "momn", "moms"] for i in range(1, 11)]], 4, 1)

# Factors
wfa = wb.create_sheet("Factors")
wfa["A1"] = "REAL DATA. Fama-French factors and the momentum factor, % per month. Source: French library."; wfa["A1"].font = grey
fa = rd("factors"); header(wfa, 3, list(fa.columns), 9); write_block(wfa, fa, 4, 1)

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
lines = [("Week 7 dataset: portfolio sorts and Fama-MacBeth regressions", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("Sorts_Lab: mean returns of decile portfolios and the high-minus-low spread for any period (formulas on Deciles).", norm),
 ("FM_Lab: Fama-MacBeth regressions by formula, one cross-sectional SLOPE per month across the 25 size-B/M portfolios, July 1963 to October 2026.", norm),
 ("Deciles: monthly value- and equal-weighted returns of B/M deciles and prior-return (momentum) deciles, January 1927 to October 2026.", norm),
 ("SBM25, SMOM25, SBM100: returns and characteristics of the 25 size-B/M, 25 size-momentum and 100 size-B/M portfolios, July 1963 to October 2026.", norm),
 ("Firms: number of firms and average firm size in each decile. Factors: Mkt-RF, SMB, HML, RF and Mom, July 1926 to October 2026.", norm),
 ("", norm), ("Source and timing", bold),
 ("Kenneth R. French Data Library, CRSP vintage October 2026, downloaded 18 December 2026. B/M portfolios are formed in June of year t with book equity of the fiscal year ending in t-1 and market equity of December t-1. Momentum portfolios are formed monthly on returns from month -12 to -2. The average market cap of each portfolio is lagged one month so that it is known when the return is earned.", norm),
 ("Returns are in percent per month. Blank cells in SBM100: no firms in that portfolio in that month.", norm), ("", norm), ("SHA-256 of source files", bold)]
for fn in sorted(f for f in os.listdir(raw) if f.endswith(".zip")):
    lines.append((f"{fn}: {sha(os.path.join(raw, fn))}", Font(name="Courier New", size=9)))
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
for w in wb.worksheets:
    for row in w.iter_rows():
        for c in row:
            if c.value is not None and (c.font is None or c.font.name not in (F, "Courier New")):
                c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save(out); print("saved", out, "deciles", nD, "FM months", nM)
