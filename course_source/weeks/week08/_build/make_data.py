"""Builds week08_data.xlsx from the clean CSV files written by prep_data.py.
Usage: python make_data.py RAW_DIR OUT.xlsx"""
import sys, os, hashlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.formula import ArrayFormula

raw, out = sys.argv[1], sys.argv[2]
C = os.path.join(raw, "clean")
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF"); yellow = PatternFill("solid", fgColor="FFFF00")
rd = lambda k: pd.read_csv(os.path.join(C, f"{k}.csv"))
START, END = 196701, 202512

def header(ws, row, names, width=9, col0=1):
    for j, h in enumerate(names, start=col0):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[L(j)].width = width

def write_block(ws, df, row0, col0, int_first=True):
    vals = df.to_numpy()
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            if pd.isna(v):
                continue
            ws.cell(row=row0 + i, column=col0 + j, value=int(v) if (j == 0 and int_first) else float(v))

wb = Workbook(); ws0 = wb.active; ws0.title = "README"
fac = rd("factors"); fac = fac[(fac.yyyymm >= START) & (fac.yyyymm <= END)].reset_index(drop=True)

# Data sheets
wf = wb.create_sheet("Factors")
wf["A1"] = "REAL DATA. Monthly factor returns (%), January 1967 to December 2025. Mkt-RF, SMB, HML, RMW, CMA, RF: Fama-French five-factor file (2x3). Mom: French momentum factor. R_ME, R_IA, R_ROE, R_EG: Hou-Xue-Zhang q5 factors (global-q.org)."; wf["A1"].font = grey
header(wf, 3, list(fac.columns)); write_block(wf, fac, 4, 1)
T = len(fac); last = 3 + T
grids = [("p6", "P6", "6 portfolios on size and B/M (2x3)"), ("sbm25", "SBM25", "25 size-B/M"), ("sop25", "SOP25", "25 size-operating profitability"),
         ("sinv25", "SINV25", "25 size-investment"), ("smom25", "SMOM25", "25 size-momentum")]
for key, sh, desc in grids:
    P = rd(key); P = P[(P.yyyymm >= START) & (P.yyyymm <= END)].reset_index(drop=True); assert (P.yyyymm.to_numpy() == fac.yyyymm.to_numpy()).all()
    w = wb.create_sheet(sh); w["A1"] = f"REAL DATA. Value-weighted monthly returns (%) of the {desc} portfolios (French library, NYSE breakpoints), January 1967 to December 2025. Raw returns, not excess returns."; w["A1"].font = grey
    header(w, 3, list(P.columns), 8); write_block(w, P, 4, 1)

# GRS_Lab: FF3 on the six size-B/M portfolios
g = wb.create_sheet("GRS_Lab", 1)
g["A1"] = "The GRS test by formula: do the three Fama-French factors price the six size-B/M portfolios?"; g["A1"].font = title
g["A2"] = "Columns B-G: excess returns; H-J: factors; K-P: residuals of each portfolio's time-series regression on the three factors (coefficients from LINEST in rows 6-9 of columns S-X). Everything is a formula."; g["A2"].font = grey
R0 = 13; R1 = R0 + T - 1
header(g, R0 - 1, ["yyyymm"] + [f"exR{i}" for i in range(1, 7)] + ["Mkt-RF", "SMB", "HML"] + [f"e{i}" for i in range(1, 7)], 8)
for i in range(T):
    r = R0 + i; s = 4 + i
    g.cell(row=r, column=1, value=f"=Factors!A{s}")
    for j in range(6):
        g.cell(row=r, column=2 + j, value=f"=P6!{L(2 + j)}{s}-Factors!G{s}").number_format = "0.00"
    for j, col in enumerate(["B", "C", "D"]):
        g.cell(row=r, column=8 + j, value=f"=Factors!{col}{s}")
    for j in range(6):
        cc = L(19 + j)
        g.cell(row=r, column=11 + j, value=f"={L(2 + j)}{r}-{cc}$6-{cc}$7*$H{r}-{cc}$8*$I{r}-{cc}$9*$J{r}").number_format = "0.00"
rng = lambda c: f"${c}${R0}:${c}${R1}"
g["R5"] = "Portfolio"; g["R6"] = "alpha"; g["R7"] = "beta Mkt"; g["R8"] = "beta SMB"; g["R9"] = "beta HML"; g["R10"] = "t(alpha)"
for j in range(6):
    cc = L(19 + j); y = rng(L(2 + j)); X = f"$H${R0}:$J${R1}"
    g[f"{cc}5"] = ["SL", "SM", "SH", "BL", "BM", "BH"][j]
    g[f"{cc}6"] = f"=INDEX(LINEST({y},{X},TRUE,TRUE),1,4)"
    g[f"{cc}7"] = f"=INDEX(LINEST({y},{X},TRUE,TRUE),1,3)"
    g[f"{cc}8"] = f"=INDEX(LINEST({y},{X},TRUE,TRUE),1,2)"
    g[f"{cc}9"] = f"=INDEX(LINEST({y},{X},TRUE,TRUE),1,1)"
    g[f"{cc}10"] = f"={cc}6/INDEX(LINEST({y},{X},TRUE,TRUE),2,4)"
    for rr in range(6, 11):
        g[f"{cc}{rr}"].number_format = "0.000"
# residual covariance (divisor T-K-1), its inverse, factor moments
g["Z4"] = "Residual covariance Sigma (divisor T-K-1)"; g["Z4"].font = bold
for a in range(6):
    for b in range(6):
        g.cell(row=5 + a, column=26 + b, value=f"=SUMPRODUCT({rng(L(11 + a))},{rng(L(11 + b))})/($B$4-4)").number_format = "0.000"
g["Z12"] = "alpha_i x alpha_j"; g["Z12"].font = bold
for a in range(6):
    for b in range(6):
        g.cell(row=13 + a, column=26 + b, value=f"={L(19 + a)}$6*{L(19 + b)}$6").number_format = "0.0000"
g["AG12"] = "Factor covariance Omega"; g["AG12"].font = bold
for a in range(3):
    for b in range(3):
        g.cell(row=13 + a, column=33 + b, value=f"=_xlfn.COVARIANCE.S({rng(L(8 + a))},{rng(L(8 + b))})").number_format = "0.000"
g["AG17"] = "Factor means"; g["AG17"].font = bold
for a in range(3):
    g.cell(row=18, column=33 + a, value=f"=AVERAGE({rng(L(8 + a))})").number_format = "0.000"
g["AG20"] = "mu_a x mu_b"; g["AG20"].font = bold
for a in range(3):
    for b in range(3):
        g.cell(row=21 + a, column=33 + b, value=f"={L(33 + a)}$18*{L(33 + b)}$18").number_format = "0.0000"
labels = [(4, "T (months)", f"=COUNT({rng('A')})", "0"), (5, "N (test assets)", 6, "0"), (6, "K (factors)", 3, "0"),
          (7, "alpha' Sigma^-1 alpha (SUMPRODUCT of MINVERSE(Sigma) and the alpha outer product)", "=SUMPRODUCT(MINVERSE(Z5:AE10)*Z13:AE18)", "0.0000"),
          (8, "mu' Omega^-1 mu (squared Sharpe ratio of the factors)", "=SUMPRODUCT(MINVERSE(AG13:AI15)*AG21:AI23)", "0.0000"),
          (9, "GRS statistic", "=(B4-B5-B6)/B5*B7/(1+B8)", "0.000"),
          (10, "p value, F(N, T-N-K)", "=_xlfn.F.DIST.RT(B9,B5,B4-B5-B6)", "0.0000")]
for r, lab, f_, fmt in labels:
    g.cell(row=r, column=1, value=lab); c = g.cell(row=r, column=2, value=f_); c.number_format = fmt
g.column_dimensions["A"].width = 46
g.freeze_panes = g.cell(row=R0, column=2)

# Predictors (Chen-Zimmermann long-short returns) and Zoo_Lab
pr = rd("predictors_ls"); doc = rd("predictor_doc")
names = list(pr.columns[1:]); assert sorted(names) == sorted(doc.Acronym)
wp = wb.create_sheet("Predictors")
wp["A1"] = "REAL DATA. Monthly long-short returns (%) of 212 published predictors, reconstructed as in the original papers. Source: Chen and Zimmermann (2022), Open Source Asset Pricing, release 2026.10. Blank: not available."; wp["A1"].font = grey
header(wp, 3, ["yyyymm"] + names, 8); write_block(wp, pr, 4, 1)
P0, P1 = 4, 3 + len(pr); lastc = L(1 + len(names))
z = wb.create_sheet("Zoo_Lab", 2)
z["A1"] = "The factor zoo: published and replicated t statistics of 212 predictors, and multiple-testing thresholds"; z["A1"].font = title
z["A2"] = "Columns A-H: documentation (Chen and Zimmermann, SignalDoc). Columns I-M: formulas on the Predictors sheet. In-sample = the original paper's sample years; post-publication = from the year after publication to 2025."; z["A2"].font = grey
for r, lab, v, fmt in [(4, "Significance level (two-sided)", 0.05, "0.00"), (5, "Number of tests M", "=COUNT(K12:K300)", "0")]:
    z.cell(row=r, column=1, value=lab); c = z.cell(row=r, column=2, value=v); c.number_format = fmt
    if r == 4: c.font = blue; c.fill = yellow
summ = [(4, "Single-test threshold |t|", "=_xlfn.NORM.S.INV(1-B4/2)", "0.00"), (5, "Bonferroni threshold |t|", "=_xlfn.NORM.S.INV(1-B4/(2*B5))", "0.00"),
        (6, "Replicated in-sample t above the single-test threshold", '=COUNTIF(K12:K300,">"&E4)', "0"),
        (7, "Replicated in-sample t above 3.0 (Harvey, Liu and Zhu)", '=COUNTIF(K12:K300,">3")', "0"),
        (8, "Replicated in-sample t above the Bonferroni threshold", '=COUNTIF(K12:K300,">"&E5)', "0"),
        (9, "Mean in-sample and post-publication return (% per month)", "=AVERAGE(J12:J300)", "0.000")]
for r, lab, f_, fmt in summ:
    z.cell(row=r, column=4, value=lab); c = z.cell(row=r, column=5, value=f_); c.number_format = fmt
z["F9"] = "=AVERAGE(L12:L300)"; z["F9"].number_format = "0.000"
z.column_dimensions["D"].width = 52
header(z, 11, ["Acronym", "Authors", "Year", "Journal", "Sample start", "Sample end", "Published t", "Description",
               "Months in sample", "In-sample mean", "In-sample t", "Post-pub. mean", "Post-pub. months"], 11)
z.column_dimensions["B"].width = 22; z.column_dimensions["H"].width = 30
yy = f"Predictors!$A${P0}:$A${P1}"
for i, row in enumerate(doc.itertuples(index=False)):
    r = 12 + i
    for j, v in enumerate([row.Acronym, row.Authors, int(row.Year), row.Journal, int(row.SampleStartYear), int(row.SampleEndYear),
                           None if pd.isna(row._6) else float(row._6), row.LongDescription]):
        if v is not None:
            z.cell(row=r, column=1 + j, value=v)
    col = f"INDEX(Predictors!$B${P0}:${lastc}${P1},0,MATCH($A{r},Predictors!$B$3:${lastc}$3,0))"
    lo, hi = f"$E{r}*100+1", f"$F{r}*100+12"
    z.cell(row=r, column=9, value=f'=COUNTIFS({yy},">="&{lo},{yy},"<="&{hi},{col},"<>")')
    z.cell(row=r, column=10, value=f'=AVERAGEIFS({col},{yy},">="&{lo},{yy},"<="&{hi})').number_format = "0.000"
    z.cell(row=r, column=11, value=f'=J{r}/(SQRT(SUMPRODUCT(({yy}>={lo})*({yy}<={hi})*({col}<>"")*({col}-J{r})^2)/(I{r}-1))/SQRT(I{r}))').number_format = "0.00"
    z.cell(row=r, column=12, value=f'=IFERROR(AVERAGEIFS({col},{yy},">="&(($C{r}+1)*100+1)),"")').number_format = "0.000"
    z.cell(row=r, column=13, value=f'=COUNTIFS({yy},">="&(($C{r}+1)*100+1),{col},"<>")')
z.freeze_panes = "B12"

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
lines = [("Week 8 dataset: factor models and multiple testing", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("GRS_Lab: the Gibbons-Ross-Shanken test of the Fama-French three-factor model on the six size-B/M portfolios, entirely by formula (LINEST, MINVERSE, SUMPRODUCT, F.DIST.RT).", norm),
 ("Zoo_Lab: published and replicated t statistics of 212 published predictors, in-sample and post-publication returns, and multiple-testing thresholds.", norm),
 ("Factors: Fama-French five factors, momentum and q5 factors, January 1967 to December 2025.", norm),
 ("P6, SBM25, SOP25, SINV25, SMOM25: value-weighted test portfolios from the French library, January 1967 to December 2025.", norm),
 ("Predictors: monthly long-short returns of the 212 predictors of Chen and Zimmermann (2022), January 1926 to December 2025.", norm),
 ("", norm), ("Sources", bold),
 ("Kenneth R. French Data Library, CRSP vintage October 2026, downloaded 18 December 2026. Hou, Xue and Zhang q5 factors, global-q.org, 2025 release, downloaded 19 December 2026.", norm),
 ("Chen, A. Y. and Zimmermann, T. (2022), Open source cross-sectional asset pricing, Critical Finance Review 11(2), 207-264; data release 2026.10 (openassetpricing.com), original-paper portfolios, downloaded 19 December 2026 with the openassetpricing package.", norm),
 ("", norm), ("SHA-256 of source files", bold)]
for fn in sorted(f for f in os.listdir(raw) if f.endswith(".zip") or f in ("q5_factors_monthly_2025.csv", "SignalDoc.csv", "osap_ls.csv")):
    lines.append((f"{fn}: {sha(os.path.join(raw, fn))}", Font(name="Courier New", size=9)))
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
for w in wb.worksheets:
    for row in w.iter_rows():
        for c in row:
            if c.value is not None and (c.font is None or c.font.name not in (F, "Courier New")):
                c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save(out); print("saved", out, "months", T, "predictors", len(names))
