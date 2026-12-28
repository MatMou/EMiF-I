"""Builds week09_data.xlsx from the panel written by build_panel.py.
Usage: python make_data.py RAW_DIR OUT.xlsx"""
import sys, os, hashlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

raw, out = sys.argv[1], sys.argv[2]
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF")

def header(ws, row, names, width=11, col0=1):
    for j, h in enumerate(names, start=col0):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[L(j)].width = width

p = pd.read_csv(os.path.join(raw, "sec_panel_w9.csv"))
steps = [("Firm-years with total assets in the XBRL frames, 2010-2024", len(p))]
p = p[p.sic.notna()]; steps.append(("with an SIC code", len(p)))
p["sic"] = p.sic.astype(int)
p = p[~p.sic.between(6000, 6999) & ~p.sic.between(4900, 4999)]; steps.append(("excluding financial firms (SIC 6000-6999) and utilities (4900-4999)", len(p)))
p = p.dropna(subset=["liabilities", "ppe", "op_income", "public_float"]); steps.append(("with liabilities, PP&E, operating income and public float", len(p)))
p = p.reset_index(drop=True)
cols = ["cik", "name", "sic", "fy", "assets", "liabilities", "equity", "ppe", "op_income", "net_income", "public_float"]

wb = Workbook(); ws0 = wb.active; ws0.title = "README"
wp = wb.create_sheet("Panel")
wp["A1"] = "REAL DATA. US non-financial firms filing with the SEC, fiscal years 2010-2024, $ million. Source: SEC XBRL frames API and financial statement data sets (SIC codes). Public float: end of the second quarter of the year."; wp["A1"].font = grey
header(wp, 3, cols, 11); wp.column_dimensions["B"].width = 30
vals = p[cols].to_numpy(object)
for i in range(len(p)):
    for j in range(len(cols)):
        v = vals[i, j]
        if isinstance(v, float) and np.isnan(v):
            continue
        wp.cell(row=4 + i, column=1 + j, value=(int(v) if j in (0, 2, 3) else (str(v) if j == 1 else float(v))))
wp.freeze_panes = "C4"

# FE_Lab: 40 firms observed in all 15 years
q = p[(p.assets >= 10) & (p.public_float > 0)].copy()
q["lev"] = q.liabilities / q.assets
q["mb"] = (q.liabilities + q.public_float) / q.assets
q = q[(q.lev >= 0) & (q.lev <= 1.5) & (q.mb > 0) & (q.mb <= 20)]
n_years = q.groupby("cik").fy.nunique()
bal = sorted(n_years[n_years == 15].index)
rng = np.random.default_rng(20260304)
firms = sorted(rng.choice(bal, 40, replace=False))
s = q[q.cik.isin(firms)].sort_values(["cik", "fy"]).reset_index(drop=True)
assert len(s) == 600
w = wb.create_sheet("FE_Lab", 1)
w["A1"] = "Fixed effects by formula: 40 firms observed every year from 2010 to 2024 (a balanced panel of 600 firm-years; same filters as the notebook, no winsorising)"; w["A1"].font = title
w["A2"] = "Columns C-H are data; I-L build the variables; M-P subtract firm means (one-way within transformation); Q-U subtract firm and year means and add back the grand mean (two-way, exact in a balanced panel). Rows 4-9 hold the LINEST estimates."; w["A2"].font = grey
H = 12; R0 = H + 1; R1 = H + 600
names = ["cik", "fy", "assets", "liabilities", "ppe", "op_income", "public_float", "", "lev", "prof", "tang", "size", "mb",
         "lev - firm mean", "prof - firm mean", "tang - firm mean", "size - firm mean", "mb - firm mean",
         "lev two-way", "prof two-way", "tang two-way", "size two-way", "mb two-way"]
header(w, H, names, 10)
for i, row in enumerate(s.itertuples(index=False)):
    r = R0 + i
    for j, v in enumerate([row.cik, row.fy, row.assets, row.liabilities, row.ppe, row.op_income, row.public_float]):
        w.cell(row=r, column=1 + j, value=int(v) if j < 2 else float(v))
    w.cell(row=r, column=9, value=f"=D{r}/C{r}"); w.cell(row=r, column=10, value=f"=F{r}/C{r}"); w.cell(row=r, column=11, value=f"=E{r}/C{r}")
    w.cell(row=r, column=12, value=f"=LN(C{r})"); w.cell(row=r, column=13, value=f"=(D{r}+G{r})/C{r}")
    for k in range(5):
        src = L(9 + k); rng_s = f"${src}${R0}:${src}${R1}"
        w.cell(row=r, column=14 + k, value=f"={src}{r}-AVERAGEIF($A${R0}:$A${R1},$A{r},{rng_s})")
        w.cell(row=r, column=19 + k, value=f"={src}{r}-AVERAGEIF($A${R0}:$A${R1},$A{r},{rng_s})-AVERAGEIF($B${R0}:$B${R1},$B{r},{rng_s})+AVERAGE({rng_s})")
    for c in range(9, 24):
        w.cell(row=r, column=c).number_format = "0.0000"
w["A4"] = "Estimator"; w["B4"] = "prof"; w["C4"] = "tang"; w["D4"] = "size"; w["E4"] = "mb"
for c in "ABCDE":
    w[f"{c}4"].font = bold
specs = [(5, "Pooled OLS (with constant)", f"$I${R0}:$I${R1}", f"$J${R0}:$M${R1}", "TRUE"),
         (7, "Firm fixed effects (one-way within)", f"$N${R0}:$N${R1}", f"$O${R0}:$R${R1}", "FALSE"),
         (9, "Firm and year fixed effects (two-way within)", f"$S${R0}:$S${R1}", f"$T${R0}:$W${R1}", "FALSE")]
for r, lab, y, X, cst in specs:
    w.cell(row=r, column=1, value=lab); w.cell(row=r + 1, column=1, value="   standard error from LINEST (ignores the absorbed fixed effects)")
    for k in range(4):    # LINEST returns coefficients in reverse order of the X columns
        w.cell(row=r, column=2 + k, value=f"=INDEX(LINEST({y},{X},{cst},TRUE),1,{4 - k})").number_format = "0.0000"
        w.cell(row=r + 1, column=2 + k, value=f"=INDEX(LINEST({y},{X},{cst},TRUE),2,{4 - k})").number_format = "0.0000"
w.column_dimensions["A"].width = 46
w.freeze_panes = w.cell(row=R0, column=3)

def sha(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()
fdir = os.path.join(raw, "frames"); frames = sorted(os.path.join(fdir, f) for f in os.listdir(fdir)) if os.path.isdir(fdir) else []
lines = [("Week 9 dataset: panel methods in corporate finance", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("FE_Lab: pooled OLS, one-way and two-way fixed-effects estimates of a leverage regression by formula, on a balanced panel of 40 firms.", norm),
 (f"Panel: {len(p):,} firm-years of {p.cik.nunique():,} US non-financial firms, fiscal years 2010-2024, with the raw accounting items in $ million.", norm),
 ("", norm), ("Source", bold),
 ("U.S. Securities and Exchange Commission, XBRL frames API (data.sec.gov/api/xbrl/frames), us-gaap tags Assets, Liabilities (or LiabilitiesAndStockholdersEquity minus StockholdersEquity), StockholdersEquity, PropertyPlantAndEquipmentNet, OperatingIncomeLoss, NetIncomeLoss; dei tag EntityPublicFloat. SIC codes from the SEC financial statement data sets (sub.txt files). Downloaded 18-19 December 2026.", norm),
 ("Balance-sheet items are values at the calendar year end; operating and net income are calendar-year flows; public float, the market value of shares held by non-affiliates, is measured at the end of the second quarter.", norm),
 ("", norm), ("Sample construction", bold)]
for lab, n in steps:
    lines.append((f"{lab}: {n:,}", norm))
lines += [("", norm), (f"SHA-256 of sec_panel_w9.csv: {sha(os.path.join(raw, 'sec_panel_w9.csv'))}", Font(name="Courier New", size=9))]
if frames:
    lines.append((f"SHA-256 of the {len(frames)} frame files (concatenated in name order): " + hashlib.sha256(b"".join(open(f, "rb").read() for f in frames)).hexdigest(), Font(name="Courier New", size=9)))
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None and (c.font is None or c.font.name not in (F, "Courier New")):
                c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save(out); print("saved", out, "rows", len(p), "balanced firms available", len(bal))
