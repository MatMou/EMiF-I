"""Builds week10_data.xlsx from the panel written by build_panel.py.
Usage: python make_data.py RAW_DIR OUT.xlsx"""
import sys, os, hashlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

raw, out = sys.argv[1], sys.argv[2]
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF"); yellow = PatternFill("solid", fgColor="FFFF00")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF")

def header(ws, row, names, width=11, col0=1):
    for j, h in enumerate(names, start=col0):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[L(j)].width = width

p = pd.read_csv(os.path.join(raw, "sec_panel_w10.csv"))
p = p[p.sic.notna()].copy(); p["sic"] = p.sic.astype(int)
p = p[~p.sic.between(6000, 6999) & ~p.sic.between(4900, 4999)]
steps = []

# 1. The 163(j) sample: firms with three years (2015-2017) of interest, EBITDA and assets, positive EBITDA and interest, assets >= $100m
q = p[p.fy.between(2012, 2023)].dropna(subset=["assets", "liabilities"]).copy(); q["ebitda"] = q.op_income + q.da
bad_int = (q.interest / q.assets > 0.25); n_bad = int(bad_int.sum()); q.loc[bad_int, "interest"] = np.nan   # implausible: XBRL scale errors
pre = q[q.fy.between(2015, 2017)].dropna(subset=["interest", "ebitda", "assets"])
g = pre.groupby("cik").agg(n=("fy", "size"), i=("interest", "sum"), e=("ebitda", "sum"), a=("assets", "mean"))
steps.append(("Non-financial, non-utility firms with interest, EBITDA and assets in each of 2015-2017", int((g.n == 3).sum())))
g = g[(g.n == 3) & (g.e > 0) & (g.i > 0)]; steps.append(("... with positive total EBITDA and interest over 2015-2017", len(g)))
g = g[g.a >= 100]; steps.append(("... and average assets of at least $100 million", len(g)))
q = q[q.cik.isin(g.index)].sort_values(["cik", "fy"]).reset_index(drop=True)
firms = sorted(q.cik.unique())

wb = Workbook(); ws0 = wb.active; ws0.title = "README"
wf = wb.create_sheet("Firms163j")
wf["A1"] = "One row per firm: the 2015-2017 ratio of interest expense to EBITDA (formulas on Panel163j) and the treatment indicator (ratio above the threshold in DiD_Lab!B4)."; wf["A1"].font = grey
header(wf, 3, ["cik", "interest 2015-17", "EBITDA 2015-17", "ratio", "treated"], 14)
nP = len(q); P0, P1 = 4, 3 + nP
for i, c in enumerate(firms):
    r = 4 + i
    wf.cell(row=r, column=1, value=int(c))
    wf.cell(row=r, column=2, value=f'=SUMIFS(Panel163j!$E${P0}:$E${P1},Panel163j!$A${P0}:$A${P1},A{r},Panel163j!$B${P0}:$B${P1},">=2015",Panel163j!$B${P0}:$B${P1},"<=2017")')
    wf.cell(row=r, column=3, value=f'=SUMIFS(Panel163j!$F${P0}:$F${P1},Panel163j!$A${P0}:$A${P1},A{r},Panel163j!$B${P0}:$B${P1},">=2015",Panel163j!$B${P0}:$B${P1},"<=2017")')
    wf.cell(row=r, column=4, value=f"=B{r}/C{r}").number_format = "0.000"
    wf.cell(row=r, column=5, value=f"=IF(D{r}>DiD_Lab!$B$4,1,0)")
F1 = 3 + len(firms)

wp = wb.create_sheet("Panel163j")
wp["A1"] = "REAL DATA. Firm-years 2012-2023 of the firms in Firms163j, $ million. EBITDA = operating income + depreciation and amortisation. Source: SEC XBRL frames API."; wp["A1"].font = grey
header(wp, 3, ["cik", "fy", "assets", "liabilities", "interest", "ebitda", "treated", "post (fy >= 2018)", "interest / assets (%)", "leverage", "treated x post"], 12)
for i, row in enumerate(q.itertuples(index=False)):
    r = 4 + i
    wp.cell(row=r, column=1, value=int(row.cik)); wp.cell(row=r, column=2, value=int(row.fy)); wp.cell(row=r, column=3, value=float(row.assets)); wp.cell(row=r, column=4, value=float(row.liabilities))
    if not pd.isna(row.interest): wp.cell(row=r, column=5, value=float(row.interest))
    if not pd.isna(row.ebitda): wp.cell(row=r, column=6, value=float(row.ebitda))
    wp.cell(row=r, column=7, value=f"=INDEX(Firms163j!$E$4:$E${F1},MATCH(A{r},Firms163j!$A$4:$A${F1},0))")
    wp.cell(row=r, column=8, value=f"=IF(B{r}>=2018,1,0)")
    wp.cell(row=r, column=9, value=f'=IF(E{r}="","",100*E{r}/C{r})').number_format = "0.000"
    wp.cell(row=r, column=10, value=f"=D{r}/C{r}").number_format = "0.000"
    wp.cell(row=r, column=11, value=f"=G{r}*H{r}")
wp.freeze_panes = "C4"

# DiD_Lab: the 2x2 by formula
w = wb.create_sheet("DiD_Lab", 1)
w["A1"] = "Difference-in-differences by formula: interest expense / assets around the 2018 limit on interest deductibility"; w["A1"].font = title
w["A2"] = "Treated: firms whose 2015-2017 interest expense exceeded the threshold share of EBITDA (the law allows 30% of adjusted taxable income). Post: fiscal years 2018-2023; pre: 2012-2017."; w["A2"].font = grey
w["A4"] = "Threshold (interest / EBITDA)"; w["B4"] = 0.30; w["B4"].font = blue; w["B4"].fill = yellow
w["A5"] = "Treated firms"; w["B5"] = f"=SUM(Firms163j!E4:E{F1})"; w["A6"] = "Control firms"; w["B6"] = f"=COUNT(Firms163j!A4:A{F1})-B5"
y = f"Panel163j!$I${P0}:$I${P1}"; T = f"Panel163j!$G${P0}:$G${P1}"; Po = f"Panel163j!$H${P0}:$H${P1}"
header(w, 8, ["Mean of interest / assets (%)", "Pre (2012-2017)", "Post (2018-2023)", "Post - pre"], 18); w.column_dimensions["A"].width = 34
for r, lab, tv in [(9, "Treated", 1), (10, "Control", 0)]:
    w.cell(row=r, column=1, value=lab)
    w.cell(row=r, column=2, value=f"=AVERAGEIFS({y},{T},{tv},{Po},0)").number_format = "0.000"
    w.cell(row=r, column=3, value=f"=AVERAGEIFS({y},{T},{tv},{Po},1)").number_format = "0.000"
    w.cell(row=r, column=4, value=f"=C{r}-B{r}").number_format = "0.000"
w["A11"] = "Treated - control"; w["B11"] = "=B9-B10"; w["C11"] = "=C9-C10"; w["D11"] = "=D9-D10"
for c in "BCD":
    w[f"{c}11"].number_format = "0.000"
w["A12"] = "Difference-in-differences"; w["A12"].font = bold; w["D12"] = "=D11"; w["D12"].font = bold; w["D12"].number_format = "0.000"
w["A14"] = "The same estimate from a regression (LINEST of interest/assets on treated, post, treated x post; non-blank rows only):"; w["A14"].font = grey
w["A15"] = "Coefficient on treated x post"; w["A15"].font = bold
w["A16"] = "Note: LINEST needs rows without blanks, so the regression uses the sheet RegData, which copies the non-blank rows."
w["B15"] = "=INDEX(LINEST(RegData!$D$4:$D$20000,RegData!$A$4:$C$20000,TRUE,TRUE),1,1)"
w["B15"].number_format = "0.000"
# mean by year and group, for the event-study chart
header(w, 18, ["Fiscal year", "Treated mean", "Control mean", "Difference"], 14)
for k, yr in enumerate(range(2012, 2024)):
    r = 19 + k; w.cell(row=r, column=1, value=yr)
    w.cell(row=r, column=2, value=f"=AVERAGEIFS({y},{T},1,Panel163j!$B${P0}:$B${P1},A{r})").number_format = "0.000"
    w.cell(row=r, column=3, value=f"=AVERAGEIFS({y},{T},0,Panel163j!$B${P0}:$B${P1},A{r})").number_format = "0.000"
    w.cell(row=r, column=4, value=f"=B{r}-C{r}").number_format = "0.000"

# RegData: non-blank rows with fixed treatment at 0.30 (values computed from the same data), for LINEST
rd = q.copy(); ratio = g.i / g.e; rd["treated"] = rd.cik.map(ratio > 0.30).astype(int); rd["post"] = (rd.fy >= 2018).astype(int)
rd["y"] = 100 * rd.interest / rd.assets; rd = rd.dropna(subset=["y"])
wr = wb.create_sheet("RegData")
wr["A1"] = "Non-blank firm-years of Panel163j with the threshold fixed at 0.30, for the LINEST check in DiD_Lab (columns: treated, post, treated x post, interest/assets %)."; wr["A1"].font = grey
header(wr, 3, ["treated", "post", "treated x post", "interest / assets (%)"], 14)
for i, row in enumerate(rd.itertuples(index=False)):
    r = 4 + i
    wr.cell(row=r, column=1, value=int(row.treated)); wr.cell(row=r, column=2, value=int(row.post)); wr.cell(row=r, column=3, value=f"=A{r}*B{r}"); wr.cell(row=r, column=4, value=float(row.y))
w["B15"] = f"=INDEX(LINEST(RegData!$D$4:$D${3 + len(rd)},RegData!$A$4:$C${3 + len(rd)},TRUE,TRUE),1,1)"

# 2. Simulation panel: real leverage of firms observed 2012-2023, with SIMULATED staggered treatment
s = p[p.fy.between(2012, 2023) & (p.assets >= 10)].dropna(subset=["liabilities"]).copy(); s["lev"] = s.liabilities / s.assets
s = s[(s.lev >= 0) & (s.lev <= 1.5)]
n_y = s.groupby("cik").fy.nunique(); bal = n_y[n_y == 12].index
s = s[s.cik.isin(bal)].sort_values(["cik", "fy"]).reset_index(drop=True)
rng = np.random.default_rng(20260311)
ids = np.array(sorted(s.cik.unique())); cohort = dict(zip(ids, rng.choice([2014, 2017, 2020], len(ids))))
s["cohort"] = s.cik.map(cohort)
ws_ = wb.create_sheet("SimPanel")
ws_["A1"] = "REAL leverage (liabilities / assets) of firms observed every year 2012-2023, with a SIMULATED staggered treatment: each firm is randomly assigned to a cohort first treated in 2014, 2017 or 2020, and its leverage rises by its cohort's slope (Bacon_Lab B4:B6; 3, 2 and 1 points per year by default) for each year since treatment."; ws_["A1"].font = grey
header(ws_, 3, ["cik", "fy", "leverage (real)", "cohort", "years treated", "effect", "outcome y"], 12)
for i, row in enumerate(s.itertuples(index=False)):
    r = 4 + i
    ws_.cell(row=r, column=1, value=int(row.cik)); ws_.cell(row=r, column=2, value=int(row.fy)); ws_.cell(row=r, column=3, value=float(row.lev)); ws_.cell(row=r, column=4, value=int(row.cohort))
    ws_.cell(row=r, column=5, value=f"=MAX(0,B{r}-D{r}+1)"); ws_.cell(row=r, column=6, value=f"=INDEX(Bacon_Lab!$B$4:$B$6,MATCH(D{r},Bacon_Lab!$A$4:$A$6,0))*E{r}").number_format = "0.000"
    ws_.cell(row=r, column=7, value=f"=C{r}+F{r}").number_format = "0.0000"
S0, S1 = 4, 3 + len(s)

# Bacon_Lab: cohort-year means, the six 2x2 comparisons and their Goodman-Bacon weights
b = wb.create_sheet("Bacon_Lab", 2)
b["A1"] = "Goodman-Bacon decomposition by formula: the static two-way fixed effects estimate as a weighted average of 2x2 comparisons"; b["A1"].font = title
b["A2"] = "SIMULATED treatment on real leverage (sheet SimPanel). Three cohorts first treated in 2014, 2017 and 2020; no never-treated firms. Change the yellow cells to change the effects."; b["A2"].font = grey
b["C3"] = "Effect per year since treatment (leverage points), by cohort"; b["C3"].font = grey
for rr, gk, sl in [(4, 2014, 0.03), (5, 2017, 0.02), (6, 2020, 0.01)]:
    b.cell(row=rr, column=1, value=gk); c_ = b.cell(row=rr, column=2, value=sl); c_.font = blue; c_.fill = yellow
header(b, 8, ["Cohort", "Firms", "Share n_k", "Share of years treated D_k"] + [str(yv) for yv in range(2012, 2024)], 9)
b.column_dimensions["A"].width = 44
yv = f"SimPanel!$G${S0}:$G${S1}"; cv = f"SimPanel!$D${S0}:$D${S1}"; fv = f"SimPanel!$B${S0}:$B${S1}"
for k, gk in enumerate([2014, 2017, 2020]):
    r = 9 + k; b.cell(row=r, column=1, value=gk)
    b.cell(row=r, column=2, value=f"=COUNTIFS({cv},A{r},{fv},2012)")
    b.cell(row=r, column=3, value=f"=B{r}/SUM($B$9:$B$11)").number_format = "0.000"
    b.cell(row=r, column=4, value=f"=(2023-A{r}+1)/12").number_format = "0.000"
    for j, yr in enumerate(range(2012, 2024)):
        b.cell(row=r, column=5 + j, value=f"=AVERAGEIFS({yv},{cv},$A{r},{fv},{yr})").number_format = "0.0000"
# helper: average of a cohort's means over a year window: columns E (2012) to P (2023)
col = lambda yr: L(5 + yr - 2012)
def win(r, a, z):
    return f"AVERAGE({col(a)}{r}:{col(z)}{r})"
header(b, 13, ["Comparison", "Treated cohort", "Control cohort", "Window", "2x2 DiD", "Weight", "Weight x DiD"], 13)
comps = []
for (rk, k), (rl, l) in [((9, 2014), (10, 2017)), ((9, 2014), (11, 2020)), ((10, 2017), (11, 2020))]:
    # early k treated vs late l not yet treated: window [2012, l-1]
    comps.append((f"{k} vs {l} (not yet treated)", k, l, f"2012-{l - 1}", f"=({win(rk, k, l - 1)}-{win(rk, 2012, k - 1)})-({win(rl, k, l - 1)}-{win(rl, 2012, k - 1)})", rk, rl, "early"))
    # late l treated vs early k already treated: window [k, 2023]
    comps.append((f"{l} vs {k} (already treated)", l, k, f"{k}-2023", f"=({win(rl, l, 2023)}-{win(rl, k, l - 1)})-({win(rk, l, 2023)}-{win(rk, k, l - 1)})", rl, rk, "late"))
for i, (lab, tk, ck, wnd, f_, rt, rc, kind) in enumerate(comps):
    r = 14 + i
    b.cell(row=r, column=1, value=lab); b.cell(row=r, column=2, value=tk); b.cell(row=r, column=3, value=ck); b.cell(row=r, column=4, value=wnd)
    b.cell(row=r, column=5, value=f_).number_format = "0.0000"
    # Goodman-Bacon (2021), Theorem 1 weights, unnormalised (normalised in column F by their sum)
    nk, nl, Dk, Dl = (f"C{rt}", f"C{rc}", f"D{rt}", f"D{rc}") if kind == "early" else (f"C{rc}", f"C{rt}", f"D{rc}", f"D{rt}")
    nkl = f"({nk}/({nk}+{nl}))"
    if kind == "early":
        wexpr = f"(({nk}+{nl})*(1-{Dl}))^2*{nkl}*(1-{nkl})*(({Dk}-{Dl})/(1-{Dl}))*((1-{Dk})/(1-{Dl}))"
    else:
        wexpr = f"(({nk}+{nl})*{Dk})^2*{nkl}*(1-{nkl})*({Dl}/{Dk})*(({Dk}-{Dl})/{Dk})"
    b.cell(row=r, column=8, value=f"={wexpr}").number_format = "0.000000"
for i in range(6):
    r = 14 + i
    b.cell(row=r, column=6, value=f"=H{r}/SUM($H$14:$H$19)").number_format = "0.000"
    b.cell(row=r, column=7, value=f"=E{r}*F{r}").number_format = "0.0000"
b["H13"] = "unnormalised weight"; b["H13"].font = grey
b["A21"] = "Two-way fixed effects estimate = sum of weight x DiD"; b["A21"].font = bold; b["G21"] = "=SUM(G14:G19)"; b["G22"].number_format = "0.0000"; b["G21"].font = bold
b["A22"] = "True average effect on treated firm-years"; b["G22"] = f"=AVERAGEIFS(SimPanel!$F${S0}:$F${S1},SimPanel!$E${S0}:$E${S1},\">0\")"; b["G22"].number_format = "0.0000"

def sha(path): return hashlib.sha256(open(path, "rb").read()).hexdigest()
lines = [("Week 10 dataset: difference-in-differences", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("DiD_Lab: the 2x2 difference-in-differences of interest expense / assets for firms affected and unaffected by the 2018 limit on interest deductibility, by formula and by LINEST.", norm),
 ("Bacon_Lab: the Goodman-Bacon decomposition of a two-way fixed-effects estimate in a staggered design, by formula, on the simulated panel.", norm),
 (f"Firms163j and Panel163j: {len(firms):,} firms and {nP:,} firm-years, 2012-2023 (REAL DATA). RegData: the non-blank rows used by LINEST.", norm),
 (f"SimPanel: {len(s):,} firm-years of {len(bal):,} firms observed every year 2012-2023, real leverage with a SIMULATED staggered treatment.", norm),
 ("", norm), ("Source", bold),
 ("U.S. Securities and Exchange Commission, XBRL frames API: us-gaap Assets, Liabilities (or LiabilitiesAndStockholdersEquity minus StockholdersEquity), InterestExpense, OperatingIncomeLoss, DepreciationDepletionAndAmortization (else DepreciationAndAmortization). SIC codes from the SEC financial statement data sets. Downloaded 18-19 December 2026.", norm),
 (f"Interest expense above 25% of assets is treated as a reporting error and set to missing ({n_bad} firm-years). Financial firms (SIC 6000-6999) and utilities (4900-4999) are excluded. InterestExpense is used for all years; its coverage falls in 2024 as filers move to newer tags, so the sample ends in 2023.", norm),
 ("", norm), ("Sample construction (163(j) case)", bold)]
for lab, n in steps:
    lines.append((f"{lab}: {n:,}", norm))
lines += [("", norm), (f"SHA-256 of sec_panel_w10.csv: {sha(os.path.join(raw, 'sec_panel_w10.csv'))}", Font(name="Courier New", size=9))]
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if c.value is not None and (c.font is None or c.font.name not in (F, "Courier New")):
                c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save(out); print("saved", out, "163j firms", len(firms), "rows", nP, "| sim firms", len(bal), "rows", len(s))
