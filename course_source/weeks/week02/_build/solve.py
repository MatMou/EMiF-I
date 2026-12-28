"""Computes every number in the Week 2 problem set solutions from week02_data.xlsx (writes ../solution_numbers.tex)."""
import numpy as np
import pandas as pd
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week02_data.xlsx"
S = pd.read_excel(DATA, sheet_name=None, header=1)
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

# Q1: arithmetic by hand
p0, p1, f, dv = 12.50, 60.0, 0.2, 0.10
put("qOneR", 100 * ((p1 * f + dv) / p0 - 1)); put("qOneNaive", 100 * (p1 / p0 - 1), "{:.0f}")
r = np.array([0.10, -0.20, 0.15])
put("qOneComp", 100 * (np.prod(1 + r) - 1)); put("qOneSum", 100 * r.sum())
put("qOneLogSum", np.log1p(r).sum(), "{:.4f}"); put("qOneGeo", 100 * (np.prod(1 + r) ** (1 / 3) - 1))
put("qOneAr", 100 * r.mean())
w = np.array([0.6, 0.4]); ra = np.array([0.10, -0.20])
put("qOnePort", 100 * (w @ ra)); put("qOnePortLog", 100 * np.log1p(w @ ra))
put("qOneWLog", 100 * (w @ np.log1p(ra)))

# Q2: Shiller, two 50-year periods
sh = S["Shiller_SP500"].dropna(subset=["P", "D"]).reset_index(drop=True)
sh["Rt"] = (sh["P"] + sh["D"] / 12) / sh["P"].shift(1) - 1
sh["Rp"] = sh["P"] / sh["P"].shift(1) - 1
sh["dy"] = sh["D"] / sh["P"]
def per(a, b):
    x = sh[(sh.month >= a) & (sh.month <= b)]
    gt = np.exp(12 * np.log1p(x.Rt).mean()) - 1; gp = np.exp(12 * np.log1p(x.Rp).mean()) - 1
    return gt, gp, x.dy.mean(), len(x)
for tag, (a, b) in {"E": ("1872-01", "1921-12"), "L": ("1976-01", "2025-12")}.items():
    gt, gp, dy, n = per(a, b)
    put(f"qTwoTot{tag}", 100 * gt); put(f"qTwoPr{tag}", 100 * gp); put(f"qTwoDY{tag}", 100 * dy)
    put(f"qTwoShare{tag}", 100 * (1 - np.log1p(gp) / np.log1p(gt)), "{:.0f}"); put(f"qTwoN{tag}", n, "{:d}")

# Q3: permno 10321
m = S["CRSP_Monthly"]; d = S["Delistings"]
x = m[(m.permno == 10321) & (m.month >= "2001-09")].copy().reset_index(drop=True)
x["ret_calc"] = (x.prc.abs() * x.split_factor + x["div"]) / x.prc.abs().shift(1) - 1
x["naive"] = x.prc.abs() / x.prc.abs().shift(1) - 1
put("qThreeExch", int(x.exchcd.iloc[0]), "{:d}")
for i, row in x.iterrows():
    tag = "abcdefghij"[i]
    put(f"qThreeP{tag}", row.prc, "{:.3f}"); put(f"qThreeM{tag}", pd.Period(row.month, "M").strftime("%B %Y"))
    put(f"qThreeS{tag}", row.split_factor, "{:g}"); put(f"qThreeSh{tag}", row.shrout, "{:,.0f}")
    if i > 0:
        put(f"qThreeR{tag}", 100 * row.ret_calc); put(f"qThreeN{tag}", 100 * row.naive, "{:.1f}")
    put(f"qThreeME{tag}", abs(row.prc) * row.shrout / 1000, "{:.2f}")
NQ3 = len(x)
dl = d[d.permno == 10321].iloc[0]
put("qThreeDlCode", int(dl.dlstcd), "{:d}"); put("qThreeDlMonth", pd.Period(dl.dlst_month, "M").strftime("%B %Y"))
last_ret = x.ret_calc.iloc[-1]
put("qThreeLast", 100 * last_ret)
put("qThreeThirty", 100 * ((1 + last_ret) * 0.70 - 1)); put("qThreeFiftyFive", 100 * ((1 + last_ret) * 0.45 - 1))
rs = x[x.split_factor != 1].iloc[0]
put("qThreeRSmonth", pd.Period(rs.month, "M").strftime("%B %Y"))
negm = x[x.prc < 0]
put("qThreeNeg", ", ".join(pd.Period(v, "M").strftime("%B %Y") for v in negm.month) if len(negm) else "none")

# Q4: SEC filing lags
sec = S["SEC_10K_2024"]
dl_map = {"1-LAF": 60, "2-ACC": 75, "4-NON": 90}
for s_, k in [("1-LAF", "Laf"), ("2-ACC", "Acc"), ("4-NON", "Non")]:
    v = sec.loc[sec.filer_status == s_, "lag_days"]
    put(f"qFourLate{k}", 100 * (v > dl_map[s_]).mean(), "{:.1f}"); put(f"qFourLateN{k}", int((v > dl_map[s_]).sum()), "{:,d}")
    put(f"qFourNotPub{k}", 100 * (v > 92).mean(), "{:.1f}")
put("qFourNotPubAll", 100 * (sec.lag_days > 92).mean(), "{:.1f}")
j = sec[sec.fye_month == 6]
put("qFourJuneN", len(j), "{:d}"); put("qFourJuneMed", j.lag_days.median(), "{:.0f}")
put("qFourDecN", int((sec.fye_month == 12).sum()), "{:,d}")

# Q5: delisting and survivorship in the simulated panel
delist = d.copy()
perf = delist[delist.dlstcd // 100 == 5].merge(m.groupby("permno").exchcd.first().reset_index(), on="permno")
put("qFivePerf", len(perf), "{:d}")
for e, k in [(1, "Nyse"), (2, "Amex"), (3, "Nasdaq")]:
    v = perf[perf.exchcd == e]
    put(f"qFiveN{k}", len(v), "{:d}"); put(f"qFiveMiss{k}", 100 * v.dlret.isna().mean(), "{:.0f}")
put("qFiveMeanPerf", 100 * delist.loc[delist.dlstcd // 100 == 5, "dlret"].mean())
put("qFiveMeanMerge", 100 * delist.loc[delist.dlstcd // 100 != 5, "dlret"].mean())
c = m[m.shrcd.isin([10, 11]) & m.exchcd.isin([1, 2, 3])].copy()
win = c[(c.month >= "2001-01") & (c.month <= "2003-12")].dropna(subset=["ret"])
ew_a = win.groupby("month").ret.mean().mean()
w2 = win.merge(delist.rename(columns={"dlst_month": "month"})[["permno", "month", "dlstcd", "dlret"]], on=["permno", "month"], how="left")
fill = w2.dlret.copy(); fill[(w2.dlstcd // 100 == 5) & fill.isna()] = -0.30
w2["r30"] = np.where(fill.notna(), (1 + w2.ret) * (1 + fill) - 1, w2.ret)
ew_b = w2.groupby("month").r30.mean().mean()
rec = w2.dlret
w2["rrec"] = np.where(rec.notna(), (1 + w2.ret) * (1 + rec) - 1, w2.ret)
ew_c = w2.groupby("month").rrec.mean().mean()
put("qFiveA", 100 * 12 * ew_a); put("qFiveB", 100 * 12 * ew_b); put("qFiveC", 100 * 12 * ew_c)
put("qFiveNdl", int(w2.dlstcd.notna().sum()), "{:d}")
put("qFiveNall", win.permno.nunique(), "{:d}")
put("qFiveNdlPerf", int((w2.dlstcd // 100 == 5).sum()), "{:d}"); put("qFiveNdlMiss", int(((w2.dlstcd // 100 == 5) & w2.dlret.isna()).sum()), "{:d}")

# Q6: timing for one firm
a = S["Compustat_Annual"]; lk = S["Link"]
a["datadate"] = pd.to_datetime(a["datadate"]); a["filing_date"] = pd.to_datetime(a["filing_date"])
row = a[(a.fyr.isin([3, 6, 9])) & (a.datadate.dt.year == 2015)].merge(lk, on="gvkey").sort_values("gvkey")
row["lag"] = (row.filing_date - row.datadate).dt.days
alive_dec = set(m.loc[m.month == "2015-12", "permno"]) & set(m.loc[m.month == "2016-07", "permno"])
row = row[row.permno.isin(alive_dec) & (row.ceq > 0)]
r6 = row[row.lag > 92].iloc[0]
put("qSixFyr", pd.Timestamp(2015, int(r6.fyr), 1).strftime("%B"))
put("qSixGvkey", int(r6.gvkey), "{:d}"); put("qSixPermno", int(r6.permno), "{:d}")
put("qSixDatadate", r6.datadate.strftime("%d %B %Y")); put("qSixFiling", r6.filing_date.strftime("%d %B %Y"))
put("qSixLag", int(r6.lag), "{:d}"); put("qSixCeq", r6.ceq, "{:,.1f}")
me_dec = m[(m.permno == r6.permno) & (m.month == "2015-12")]
put("qSixMEdec", float((me_dec.prc.abs() * me_dec.shrout / 1000).iloc[0]), "{:,.1f}")
put("qSixBM", r6.ceq / float((me_dec.prc.abs() * me_dec.shrout / 1000).iloc[0]), "{:.3f}")

lines = ["% Generated by solve.py from week02_data.xlsx. Do not edit by hand."]
lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
print(NQ3, "rows for Q3")
for k, v in sorted(N.items()):
    print(f"{k:16s} {v}")
