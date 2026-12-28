import sys, hashlib
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
"""Builds week05_data.xlsx. Usage: python make_data.py RAW_DIR OUT.xlsx [FRENCH_DAILY_CSV]
RAW_DIR holds ff_daily.csv (from prep_ff_daily.py) and fred_VIXCLS.csv; the optional third argument is the original French file, used only for its SHA-256."""
import os
raw, out = sys.argv[1], sys.argv[2]
french = sys.argv[3] if len(sys.argv) > 3 else os.path.join(raw, "F-F_Research_Data_Factors_daily.csv")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "garch_cell.py")).read())
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF"); yellow = PatternFill("solid", fgColor="FFFF00")

def header(ws, row, names, width=12):
    for j, h in enumerate(names, start=1):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[row].height = 30

d = pd.read_csv(f"{raw}/ff_daily.csv", parse_dates=["date"])
v = pd.read_csv(f"{raw}/fred_VIXCLS.csv", parse_dates=["observation_date"]).rename(columns={"observation_date": "date", "VIXCLS": "VIX"})
wb = Workbook(); ws0 = wb.active; ws0.title = "README"

# GARCH_Lab
lab = d[(d.date >= "2015-01-01")].reset_index(drop=True)
r = lab["Mkt-RF"].to_numpy()
f = fit(r, "garch", "normal"); mu, om, al, be = f["params"]
ws = wb.create_sheet("GARCH_Lab")
ws["A1"] = "GARCH(1,1) by formula: daily market excess return (%), January 2015 to October 2026"; ws["A1"].font = title
ws["A2"] = "Yellow cells (blue text) are the parameters. They are set to the maximum-likelihood estimates; use Solver to maximise the log-likelihood in P9 from other starting values."; ws["A2"].font = grey
hdr = ["date", "return r (%)", "eps = r - mu", "eps^2", "sigma2 (conditional variance)", "log-likelihood term", "annualised vol (%)", "backcast weight"]
header(ws, 4, hdr, 14)
n = len(lab); r0, r1 = 5, 4 + n
for i in range(n):
    rr = r0 + i
    ws.cell(row=rr, column=1, value=lab.date[i].to_pydatetime()).number_format = "yyyy-mm-dd"
    ws.cell(row=rr, column=2, value=float(r[i])).font = blue
    ws.cell(row=rr, column=3, value=f"=B{rr}-$P$4")
    ws.cell(row=rr, column=4, value=f"=C{rr}^2")
    if i == 0:
        ws.cell(row=rr, column=5, value="=$P$5+$P$6*$P$11+$P$7*$P$11")
    else:
        ws.cell(row=rr, column=5, value=f"=$P$5+$P$6*D{rr-1}+$P$7*E{rr-1}")
    ws.cell(row=rr, column=6, value=f"=-0.5*(LN(2*PI())+LN(E{rr})+D{rr}/E{rr})")
    ws.cell(row=rr, column=7, value=f"=SQRT(252*E{rr})")
    if i < 75:
        ws.cell(row=rr, column=8, value=f"=0.94^{i}")
    for j, fm in zip(range(3, 9), ["0.0000", "0.0000", "0.0000", "0.0000", "0.00", "0.0000"]):
        ws.cell(row=rr, column=j).number_format = fm; ws.cell(row=rr, column=j).font = norm
params = [("mu (mean, % per day)", mu), ("omega", om), ("alpha", al), ("beta", be)]
ws["O3"] = "Parameter / statistic"; ws["P3"] = "Value"
for c in ("O3", "P3"): ws[c].font = hdr_font; ws[c].fill = hdr_fill
for k, (lab_, val) in enumerate(params):
    ws.cell(row=4 + k, column=15, value=lab_).font = norm
    c = ws.cell(row=4 + k, column=16, value=float(val)); c.font = blue; c.fill = yellow; c.number_format = "0.000000"
stats_ = [("Persistence alpha + beta", "=P6+P7", "0.0000"), ("Log-likelihood (maximise this)", f"=SUM(F{r0}:F{r1})", "0.00"),
          ("Unconditional variance omega/(1-alpha-beta)", "=P5/(1-P8)", "0.0000"),
          ("Backcast: weighted mean of first 75 eps^2", f"=SUMPRODUCT(H{r0}:H{r0+74},D{r0}:D{r0+74})/SUM(H{r0}:H{r0+74})", "0.0000"),
          ("Unconditional annualised vol (%)", "=SQRT(252*P10)", "0.00"),
          ("Half-life of a variance shock (days)", "=LN(0.5)/LN(P8)", "0.0"),
          ("Next-day variance forecast", f"=P5+P6*D{r1}+P7*E{r1}", "0.0000"),
          ("Next-day annualised vol forecast (%)", "=SQRT(252*P14)", "0.00"),
          ("Number of days", f"=COUNT(B{r0}:B{r1})", "0")]
for k, (lab_, fm_, nf) in enumerate(stats_):
    ws.cell(row=8 + k, column=15, value=lab_).font = norm
    c = ws.cell(row=8 + k, column=16, value=fm_); c.number_format = nf; c.font = norm
ws.column_dimensions["O"].width = 44; ws.column_dimensions["P"].width = 14
ws.freeze_panes = "B5"

# Daily_Market
wd = wb.create_sheet("Daily_Market")
wd["A1"] = "REAL DATA. Fama-French daily market excess return (Mkt-RF) and daily T-bill return (RF), percent per day, 1 July 1926 to 30 October 2026 (French library, CRSP vintage October 2026)."; wd["A1"].font = grey
header(wd, 2, ["date", "Mkt-RF", "RF"])
for i, row in enumerate(d.itertuples(index=False)):
    wd.cell(row=3 + i, column=1, value=row.date.to_pydatetime()).number_format = "yyyy-mm-dd"
    wd.cell(row=3 + i, column=2, value=float(row[1])); wd.cell(row=3 + i, column=3, value=float(row[2]))
wd.freeze_panes = "B3"

# VIX
wv = wb.create_sheet("VIX")
wv["A1"] = "REAL DATA. Chicago Board Options Exchange, CBOE Volatility Index: VIX [VIXCLS], retrieved from FRED, Federal Reserve Bank of St. Louis, 18 December 2026. Copyright Chicago Board Options Exchange, Inc. Blank = market closed."; wv["A1"].font = grey
header(wv, 2, ["date", "VIX"])
for i, row in enumerate(v.itertuples(index=False)):
    wv.cell(row=3 + i, column=1, value=row.date.to_pydatetime()).number_format = "yyyy-mm-dd"
    wv.cell(row=3 + i, column=2, value=None if pd.isna(row.VIX) else float(row.VIX))
wv.freeze_panes = "B3"

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
lines = [("Week 5 dataset: volatility modelling", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 (f"GARCH_Lab: a GARCH(1,1) model estimated by formula on {n:,} daily returns from January 2015; the parameters can be re-estimated with Solver.", norm),
 (f"Daily_Market: {len(d):,} daily market excess returns and T-bill returns, July 1926 to October 2026. Source: Kenneth R. French Data Library, downloaded 18 December 2026.", norm),
 (f"VIX: {len(v):,} daily closes of the CBOE Volatility Index, January 1990 to December 2026. Source: CBOE via FRED (series VIXCLS). Copyrighted: cite the source when using it.", norm),
 ("", norm), ("Units", bold),
 ("Returns are in percent per day (1.2 means 1.2%). Variances are therefore in percent squared per day. Annualised volatility = SQRT(252 x daily variance). VIX is an annualised volatility in percent.", norm),
 ("", norm), ("SHA-256 of source files", bold),
 (f"F-F_Research_Data_Factors_daily.csv: {sha(french) if os.path.exists(french) else 'not available'}", Font(name="Courier New", size=9)),
 (f"fred_VIXCLS.csv: {sha(f'{raw}/fred_VIXCLS.csv')}", Font(name="Courier New", size=9))]
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
wb.save(out); print("saved; GARCH lab params", np.round(f["params"], 6), "LL", round(f["loglik"], 4))
