import sys, io, hashlib
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

raw, out = sys.argv[1], sys.argv[2]
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

def write_df(ws, df, note, fmts=None, default_fmt=None):
    fmts = fmts or {}
    ws.append([note]); ws["A1"].font = grey
    ws.append(list(df.columns))
    for j in range(1, df.shape[1] + 1):
        c = ws.cell(row=2, column=j); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = max(9, min(40, len(str(df.columns[j - 1])) + 3))
    for row in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in row])
    for j, col in enumerate(df.columns, start=1):
        f = fmts.get(col, default_fmt if j > 1 else None)
        for r in range(3, len(df) + 3):
            c = ws.cell(row=r, column=j); c.font = norm
            if f: c.number_format = f
    ws.freeze_panes = "B3"; ws.row_dimensions[2].height = 30
    return len(df)

def sim_panel(n_firms, n_years, seed, firm_share_x, firm_share_u, time_share_x=0.0, time_share_u=0.0, beta=0.5):
    rng = np.random.default_rng(seed)
    f = np.repeat(np.arange(1, n_firms + 1), n_years); t = np.tile(np.arange(2015, 2015 + n_years), n_firms)
    def comp(fs, ts):
        return (np.sqrt(fs) * rng.standard_normal(n_firms)[f - 1] + np.sqrt(ts) * rng.standard_normal(n_years)[t - 2015]
                + np.sqrt(1 - fs - ts) * rng.standard_normal(len(f)))
    x = comp(firm_share_x, time_share_x); u = 2 * comp(firm_share_u, time_share_u)
    return pd.DataFrame({"firm": f, "year": t, "x": np.round(x, 4), "y": np.round(1 + beta * x + u, 4)})

wb = Workbook(); ws0 = wb.active; ws0.title = "README"
counts = {}

# ---------- SE_Lab with formulas
lab = sim_panel(20, 10, 20260121, 0.6, 0.6)
ws = wb.create_sheet("SE_Lab")
ws["A1"] = "Standard errors by formula: y = a + b x + u, 20 firms x 10 years (simulated, true b = 0.5)"; ws["A1"].font = title
ws["A2"] = "Blue = data. Black = formulas. Both x and u contain a firm component, so observations of the same firm are correlated."; ws["A2"].font = grey
hdr = ["firm", "year", "x", "y", "x - mean(x)", "y - mean(y)", "residual u", "(x - mean x) * u", "(x - mean x)^2 * u^2"]
for j, h in enumerate(hdr, start=1):
    c = ws.cell(row=4, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, horizontal="center")
    ws.column_dimensions[get_column_letter(j)].width = 13
ws.row_dimensions[4].height = 30
n = len(lab); r0, r1 = 5, 4 + n
for i, row in lab.iterrows():
    r = r0 + i
    for j, v in enumerate([row.firm, row.year, row.x, row.y], start=1):
        ws.cell(row=r, column=j, value=float(v) if j > 2 else int(v)).font = blue
    ws.cell(row=r, column=5, value=f"=C{r}-$M$6"); ws.cell(row=r, column=6, value=f"=D{r}-$M$7")
    ws.cell(row=r, column=7, value=f"=D{r}-$M$10-$M$9*C{r}"); ws.cell(row=r, column=8, value=f"=E{r}*G{r}")
    ws.cell(row=r, column=9, value=f"=E{r}^2*G{r}^2")
    for j in range(5, 10):
        ws.cell(row=r, column=j).number_format = "0.0000"; ws.cell(row=r, column=j).font = norm
rng_ = lambda col: f"{col}{r0}:{col}{r1}"
summary = [
    ("n", f"=COUNT({rng_('C')})", "0"),
    ("mean(x)", f"=AVERAGE({rng_('C')})", "0.0000"),
    ("mean(y)", f"=AVERAGE({rng_('D')})", "0.0000"),
    ("Sxx = sum (x - mean x)^2", f"=SUMPRODUCT({rng_('E')},{rng_('E')})", "0.000"),
    ("b = sum (x-mx)(y-my) / Sxx", f"=SUMPRODUCT({rng_('E')},{rng_('F')})/M8", "0.0000"),
    ("a = mean(y) - b mean(x)", "=M7-M9*M6", "0.0000"),
    ("Residual variance s^2 = SSR/(n-2)", f"=SUMSQ({rng_('G')})/(M5-2)", "0.0000"),
    ("SE(b), iid", "=SQRT(M11/M8)", "0.0000"),
    ("SE(b), White HC1", f"=SQRT(SUM({rng_('I')})*M5/(M5-2))/M8", "0.0000"),
    ("SE(b), clustered by firm", "=SQRT(SUMSQ(P5:P24)*(20/19)*((M5-1)/(M5-2)))/M8", "0.0000"),
    ("SE(b), clustered by year", "=SQRT(SUMSQ(S5:S14)*(10/9)*((M5-1)/(M5-2)))/M8", "0.0000"),
    ("SE(b), two-way (firm + year - White)", "=SQRT(M14^2+M15^2-M13^2)", "0.0000"),
    ("Ratio firm-clustered / iid", "=M14/M12", "0.00"),
]
ws["L4"] = "Statistic"; ws["M4"] = "Value"
for c in ("L4", "M4"): ws[c].font = hdr_font; ws[c].fill = hdr_fill
for k, (lab_, f_, fm) in enumerate(summary):
    ws.cell(row=5 + k, column=12, value=lab_).font = norm
    c = ws.cell(row=5 + k, column=13, value=f_); c.number_format = fm; c.font = norm
ws.column_dimensions["L"].width = 38
ws["O4"] = "firm g"; ws["P4"] = "sum over g of (x - mean x) u"; ws["R4"] = "year t"; ws["S4"] = "sum over t of (x - mean x) u"
for c in ("O4", "P4", "R4", "S4"): ws[c].font = hdr_font; ws[c].fill = hdr_fill; ws[c].alignment = Alignment(wrap_text=True)
for g in range(1, 21):
    ws.cell(row=4 + g, column=15, value=g).font = blue
    c = ws.cell(row=4 + g, column=16, value=f"=SUMIF({rng_('A')},O{4+g},{rng_('H')})"); c.number_format = "0.0000"; c.font = norm
for k, yr in enumerate(range(2015, 2025)):
    ws.cell(row=5 + k, column=18, value=yr).font = blue
    c = ws.cell(row=5 + k, column=19, value=f"=SUMIF({rng_('B')},R{5+k},{rng_('H')})"); c.number_format = "0.0000"; c.font = norm
for col in "OPRS": ws.column_dimensions[col].width = 14
counts["SE_Lab"] = n

# ---------- SE_Practice (data only)
prac = sim_panel(30, 8, 20260122, 0.3, 0.4, 0.3, 0.3)
counts["SE_Practice"] = write_df(wb.create_sheet("SE_Practice"), prac,
    "SIMULATED. 30 firms x 8 years, y = a + b x + u with firm AND year components in both x and u. Used in the problem set.", {"x": "0.0000", "y": "0.0000"})

# ---------- SEC panel
sec = pd.read_csv(f"{raw}/sec_panel_raw.csv")
sec = sec[sec.assets.notna() & (sec.assets > 0)].sort_values(["cik", "fy"])
counts["SEC_Firm_Panel"] = write_df(wb.create_sheet("SEC_Firm_Panel"), sec,
    "REAL DATA. SEC XBRL frames API, calendar-year frames 2010-2024 (balance sheet at the fiscal year-end nearest the calendar year-end; income over the fiscal year). $ million. sic from SEC Financial Statement Data Sets.",
    {"assets": "#,##0.0", "liabilities": "#,##0.0", "equity": "#,##0.0", "ppe": "#,##0.0", "op_income": "#,##0.0", "net_income": "#,##0.0"})

# ---------- French
txt = open(f"{raw}/49_Industry_Portfolios.csv", encoding="latin-1").read().splitlines()
def block(name, dl=6):
    s = next(i for i, l in enumerate(txt) if name in l); h = next(i for i in range(s, len(txt)) if txt[i].startswith(","))
    rows = []
    for l in txt[h + 1:]:
        t = l.split(",")[0].strip()
        if len(t) != dl or not t.isdigit(): break
        rows.append(l)
    d = pd.read_csv(io.StringIO("\n".join([txt[h]] + rows)), skipinitialspace=True)
    d = d.rename(columns={d.columns[0]: "date"}); d.columns = [str(c).strip() for c in d.columns]
    return d.replace([-99.99, -999], np.nan)
ret = block("Average Value Weighted Returns -- Monthly"); ret["date"] = ret["date"].astype(str).str[:4] + "-" + ret["date"].astype(str).str[4:]
bm = block("Value-Weighted Average of BE/ME", 4).rename(columns={"date": "year"})
counts["Ind49_Returns"] = write_df(wb.create_sheet("Ind49_Returns"), ret, "REAL DATA. Kenneth French library, 49 industry portfolios, value-weighted returns, percent per month (CRSP vintage October 2026). Blank = missing.", default_fmt="0.00")
counts["Ind49_BEME"] = write_df(wb.create_sheet("Ind49_BEME"), bm, "REAL DATA. Value-weighted average BE/ME of each industry for the portfolios held from July of the year shown to June of the next. Blank = missing.", default_fmt="0.000")
ff = pd.read_csv(f"{raw}/ff_monthly.csv", dtype={"date": str}); ff["date"] = ff["date"].str[:4] + "-" + ff["date"].str[4:]
counts["FF_Factors"] = write_df(wb.create_sheet("FF_Factors"), ff, "REAL DATA. Fama-French research factors, percent per month (French library, CRSP vintage October 2026).", default_fmt="0.00")

lines = [("Week 3 dataset: OLS, inference and dependence", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("SE_Lab: a 200-observation panel with formulas that compute the OLS slope and its iid, White, firm-clustered, year-clustered and two-way standard errors.", norm),
 ("SE_Practice: a second simulated panel (data only) for the problem set.", norm),
 ("SEC_Firm_Panel: REAL firm-year accounting data for US SEC filers, 2010-2024, from the SEC XBRL frames API (data.sec.gov/api/xbrl/frames), downloaded 18 December 2026. Public domain.", norm),
 ("   Tags: Assets, Liabilities (or LiabilitiesAndStockholdersEquity minus StockholdersEquity when Liabilities is not reported), StockholdersEquity, PropertyPlantAndEquipmentNet, OperatingIncomeLoss, NetIncomeLoss.", norm),
 ("   sic: latest SIC code in the SEC Financial Statement Data Sets 2012q1, 2016q1, 2020q1, 2024q1-q4; blank when not found.", norm),
 ("Ind49_Returns, Ind49_BEME, FF_Factors: REAL data from the Kenneth R. French Data Library (CRSP vintage October 2026), downloaded 18 December 2026.", norm), ("", norm),
 ("Sizes", bold)] + [(f"{k}: {v:,} rows", norm) for k, v in counts.items()] + [("", norm), ("SHA-256 of source files", bold),
 (f"49_Industry_Portfolios.csv: {sha(f'{raw}/49_Industry_Portfolios.csv')}", Font(name="Courier New", size=9)),
 (f"sec_panel_raw.csv (assembled from 105 frames files): {sha(f'{raw}/sec_panel_raw.csv')}", Font(name="Courier New", size=9))]
for i, (t, f) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = f
ws0.column_dimensions["A"].width = 170
order = ["README", "SE_Lab", "SE_Practice", "SEC_Firm_Panel", "Ind49_Returns", "Ind49_BEME", "FF_Factors"]
wb._sheets = [wb[n] for n in order]
wb.save(out); print(counts, wb.sheetnames)
