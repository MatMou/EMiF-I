import sys, hashlib
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

raw, sim, out = sys.argv[1], sys.argv[2], sys.argv[3]
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF")
yellow = PatternFill("solid", fgColor="FFFF00"); green = Font(name=F, color="008000")

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def write_df(ws, df, note, fmts):
    ws.append([note]); ws["A1"].font = grey
    ws.append(list(df.columns))
    for j in range(1, df.shape[1] + 1):
        c = ws.cell(row=2, column=j); c.font = hdr_font; c.fill = hdr_fill
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = max(11, min(40, len(str(df.columns[j-1])) + 4))
    for row in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in row])
    for j, col in enumerate(df.columns, start=1):
        f = fmts.get(col)
        for r in range(3, len(df) + 3):
            c = ws.cell(row=r, column=j); c.font = norm
            if f: c.number_format = f
    ws.freeze_panes = "A3"; ws.row_dimensions[2].height = 30
    return len(df)

# ---------- load
sh = pd.read_excel(f"{raw}/shiller_ie_data.xls", sheet_name="Data", header=None, skiprows=8)
sh = sh.iloc[:, [0, 1, 2, 3, 4, 6]]; sh.columns = ["date", "P", "D", "E", "CPI", "GS10"]
sh = sh[pd.to_numeric(sh["date"], errors="coerce").notna()].copy()
sh["date"] = sh["date"].astype(float)
yr = np.floor(sh["date"]).astype(int); mo = np.round((sh["date"] - yr) * 100).astype(int)
sh["month"] = yr.astype(str) + "-" + mo.map("{:02d}".format)
sh = sh[["month", "P", "D", "E", "CPI", "GS10"]].apply(lambda c: pd.to_numeric(c, errors="coerce") if c.name != "month" else c)
sh = sh.dropna(subset=["P"])
ff = pd.read_csv(f"{raw}/ff_monthly.csv", dtype={"date": str})
ff["month"] = ff["date"].str[:4] + "-" + ff["date"].str[4:]
ff = ff[(ff.month >= "2000-01") & (ff.month <= "2024-12")][["month", "Mkt-RF", "RF"]]
sec = pd.read_csv(f"{raw}/sec_10k_2024.csv", parse_dates=["period", "filed"])
sec = sec[["cik", "name", "sic", "filer_status", "period", "filed", "lag_days", "fye_month"]]
m = pd.read_csv(f"{sim}/sim_monthly_full.csv")[["permno", "month", "exchcd", "shrcd", "prc", "shrout", "div", "split_factor", "ret"]]
d = pd.read_csv(f"{sim}/sim_delist_full.csv")[["permno", "dlst_month", "dlstcd", "dlret"]]
a = pd.read_csv(f"{sim}/sim_acct_full.csv", parse_dates=["datadate", "filing_date"])[["gvkey", "datadate", "fyr", "ceq", "filing_date"]]
lk = pd.read_csv(f"{sim}/sim_link.csv", parse_dates=["linkdt", "linkenddt"])

wb = Workbook(); ws0 = wb.active; ws0.title = "README"
counts = {}
specs = [
 ("Shiller_SP500", sh, "REAL DATA. Robert J. Shiller, monthly S&P Composite: P = price (monthly average of daily closes), D = dividends per share at an annual rate, E = earnings at an annual rate, CPI = consumer price index, GS10 = 10-year Treasury yield (%). Month is text YYYY-MM.", {"P": "0.00", "D": "0.000", "E": "0.00", "CPI": "0.000", "GS10": "0.00"}),
 ("Market_FF", ff, "REAL DATA. Fama-French market excess return and one-month T-bill rate, percent per month, January 2000 to December 2024 (French library, CRSP vintage October 2026). Used by the simulation in the sheets below.", {"Mkt-RF": "0.00", "RF": "0.00"}),
 ("SEC_10K_2024", sec, "REAL DATA. Every original Form 10-K in the SEC Financial Statement Data Sets filed in calendar 2024 (first 10-K per company). period = fiscal year-end balance sheet date; filed = filing date; lag_days = filed minus period; filer_status: 1-LAF large accelerated, 2-ACC accelerated, 4-NON non-accelerated.", {"period": "yyyy-mm-dd", "filed": "yyyy-mm-dd"}),
 ("CRSP_Monthly", m, "SIMULATED (see README). CRSP-style monthly security file. prc: month-end price, negative when it is a bid/ask midpoint; shrout: shares outstanding (thousands); div: cash dividend per share paid in the month; split_factor: new shares per old share issued at month end (1 = none); ret: vendor holding-period return (decimal).", {"prc": "0.000", "shrout": "#,##0", "div": "0.0000", "ret": "0.0000"}),
 ("Delistings", d, "SIMULATED. One row per delisting. dlst_month: last month with a regular return; dlstcd: delisting code (2xx-3xx mergers and exchanges, 5xx performance-related); dlret: delisting return (decimal), blank when the vendor could not observe it.", {"dlret": "0.0000"}),
 ("Compustat_Annual", a, "SIMULATED. Compustat-style annual file. datadate: fiscal year-end; fyr: fiscal year-end month; ceq: book equity ($ million); filing_date: date the 10-K became public (from EDGAR, not part of Compustat).", {"datadate": "yyyy-mm-dd", "filing_date": "yyyy-mm-dd", "ceq": "#,##0.00"}),
 ("Link", lk, "SIMULATED. Link table between gvkey (accounting identifier) and permno (security identifier), valid from linkdt to linkenddt.", {"linkdt": "yyyy-mm-dd", "linkenddt": "yyyy-mm-dd"}),
]
for name, df, note, fm in specs:
    counts[name] = write_df(wb.create_sheet(name), df, note, fm)

# ---------- Return_Lab with formulas for permno 10025, 2020-01 to 2022-12
ws = wb.create_sheet("Return_Lab", 1)
ex = m[(m.permno == 10025) & (m.month >= "2019-12") & (m.month <= "2022-12")].reset_index(drop=True)
ws["A1"] = "Return lab: computing a holding-period return from price, dividend and split (permno 10025)"; ws["A1"].font = title
ws["A2"] = "Blue cells are data copied from CRSP_Monthly. Black cells are formulas. Change a price or dividend and every return updates."; ws["A2"].font = grey
hdr = ["month", "prc", "div", "split_factor", "ret (vendor)", "Total return (formula)", "Naive price change", "Error of naive", "Wealth, total return", "Wealth, naive"]
for j, h in enumerate(hdr, start=1):
    c = ws.cell(row=4, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, horizontal="center")
    ws.column_dimensions[get_column_letter(j)].width = 14
ws.row_dimensions[4].height = 32
for i, r in ex.iterrows():
    row = 5 + i
    for j, v in enumerate([r.month, r.prc, r["div"], r.split_factor, r.ret], start=1):
        c = ws.cell(row=row, column=j, value=v); c.font = blue
    ws.cell(row=row, column=2).number_format = "0.000"; ws.cell(row=row, column=3).number_format = "0.0000"
    ws.cell(row=row, column=5).number_format = "0.0000"
    if i == 0:
        ws.cell(row=row, column=9, value=1).number_format = "0.000"; ws.cell(row=row, column=10, value=1).number_format = "0.000"
        continue
    ws.cell(row=row, column=6, value=f"=(ABS(B{row})*D{row}+C{row})/ABS(B{row-1})-1").number_format = "0.0000"
    ws.cell(row=row, column=7, value=f"=ABS(B{row})/ABS(B{row-1})-1").number_format = "0.0000"
    ws.cell(row=row, column=8, value=f"=G{row}-F{row}").number_format = "0.0000"
    ws.cell(row=row, column=9, value=f"=I{row-1}*(1+F{row})").number_format = "0.000"
    ws.cell(row=row, column=10, value=f"=J{row-1}*(1+G{row})").number_format = "0.000"
    for j in range(6, 11): ws.cell(row=row, column=j).font = norm
last = 4 + len(ex)
s = last + 2
labels = [("Months", f"=COUNT(F6:F{last})", "0"),
          ("Mean monthly total return", f"=AVERAGE(F6:F{last})", "0.0000"),
          ("Mean monthly naive price change", f"=AVERAGE(G6:G{last})", "0.0000"),
          ("Max abs. difference vendor vs formula", f"=SUMPRODUCT(MAX(ABS(E6:E{last}-F6:F{last})))", "0.000000"),
          ("Geometric mean total return, per month", f"=(I{last}/I5)^(1/B{s})-1", "0.0000"),
          ("Terminal wealth ratio, total / naive", f"=I{last}/J{last}", "0.000")]
for k, (lab, f, fm) in enumerate(labels):
    ws.cell(row=s + k, column=1, value=lab).font = bold
    c = ws.cell(row=s + k, column=2, value=f); c.number_format = fm; c.font = norm
ws.column_dimensions["A"].width = 36

# ---------- README
lines = [
 ("Week 2 dataset: Financial data and return construction", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm),
 ("", norm),
 ("Real data", bold),
 ("Shiller_SP500: Robert J. Shiller's monthly S&P Composite data (ie_data.xls, shillerdata.com), downloaded 18 December 2026. Used for teaching with citation of Shiller (2015), Irrational Exuberance.", norm),
 ("Market_FF: Kenneth R. French Data Library, research factors built from the October 2026 CRSP vintage, downloaded 18 December 2026.", norm),
 ("SEC_10K_2024: U.S. Securities and Exchange Commission, Financial Statement Data Sets 2024q1 to 2024q4 (sub.txt), https://www.sec.gov/dera/data/financial-statement-data-sets. Public domain.", norm),
 ("", norm),
 ("Simulated data (CRSP_Monthly, Delistings, Compustat_Annual, Link)", bold),
 ("These sheets imitate the structure of CRSP and Compustat, which are licensed and cannot be distributed. They are produced by the function simulate() in week02_case_study.ipynb with seed 20260114.", norm),
 ("Every firm's expected return is the T-bill rate plus beta times the expected market excess return, with beta unrelated to size and book-to-market.", norm),
 ("By construction, therefore, the TRUE size premium and the TRUE value premium are both ZERO. Any premium you measure is sampling noise or a construction error.", norm),
 ("The simulation includes dividends, stock splits, reverse splits, negative (bid/ask midpoint) prices, delistings with partly missing delisting returns,", norm),
 ("   fiscal years ending in any month, 10-K filing lags drawn from the real SEC_10K_2024 sheet, and a small number of deliberate data errors to find.", norm),
 ("", norm),
 ("Units and conventions", bold),
 ("Returns in CRSP_Monthly and Delistings are decimals (0.05 = 5%). Returns in Market_FF are percent. Months are text YYYY-MM. Market equity in $ million = ABS(prc) x shrout / 1000.", norm),
 ("", norm), ("Sheets and row counts", bold),
 ("Return_Lab: formula-driven example of computing a total return from prices, dividends and a split.", norm),
]
for name, n in counts.items():
    lines.append((f"{name}: {n:,} rows", norm))
lines += [("", norm), ("SHA-256 of source files as downloaded", bold)]
for f in ["shiller_ie_data.xls", "sub_2024q1.txt", "sub_2024q2.txt", "sub_2024q3.txt", "sub_2024q4.txt"]:
    lines.append((f"{f}: {sha(f'{raw}/{f}')}", Font(name="Courier New", size=9)))
for i, (t, f) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = f
ws0.column_dimensions["A"].width = 160
wb.save(out); print(counts)
