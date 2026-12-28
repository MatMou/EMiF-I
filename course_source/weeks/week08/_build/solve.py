"""Computes every number in the Week 8 problem set solutions from week08_data.xlsx (writes ../solution_numbers.tex)."""
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week08_data.xlsx"
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

# Part A by hand
T, Nn, K, qa, qf = 600, 10, 3, 0.08, 0.05
J = (T - Nn - K) / Nn * qa / (1 + qf); put("aJ", J); put("aP", 1 - stats.f.cdf(J, Nn, T - Nn - K), "{:.4f}"); put("aDf", T - Nn - K, "{:d}")
put("aSrF", np.sqrt(qf * 12)); put("aSrAll", np.sqrt((qf + qa) * 12)); put("aCrit", stats.f.ppf(0.95, Nn, T - Nn - K))
for M, k in [(100, "Hundred"), (300, "Three")]:
    put(f"aBonf{k}", stats.norm.ppf(1 - 0.05 / (2 * M)))
p = np.array([0.001, 0.008, 0.012, 0.030, 0.200]); Mp = len(p)
holm = [p[i] <= 0.05 / (Mp - i) for i in range(Mp)]
n_holm = next((i for i, ok in enumerate(holm) if not ok), Mp); put("aHolm", n_holm, "{:d}")
for i in range(Mp):
    put(f"aHolmCut{['One', 'Two', 'Three', 'Four', 'Five'][i]}", 0.05 / (Mp - i), "{:.4f}")
cM = sum(1 / i for i in range(1, Mp + 1)); put("aCm", cM, "{:.3f}")
bhy = [p[i] <= (i + 1) * 0.05 / (Mp * cM) for i in range(Mp)]; n_bhy = max([i + 1 for i, ok in enumerate(bhy) if ok], default=0); put("aBhy", n_bhy, "{:d}")
for i in range(Mp):
    put(f"aBhyCut{['One', 'Two', 'Three', 'Four', 'Five'][i]}", (i + 1) * 0.05 / (Mp * cM), "{:.4f}")
put("aBest", 100 * (1 - 0.975 ** 20), "{:.0f}"); put("aBonfN", int((p <= 0.05 / Mp).sum()), "{:d}"); put("aSingleN", int((p <= 0.05).sum()), "{:d}")

# Data
fac = pd.read_excel(DATA, sheet_name="Factors", header=2).set_index("yyyymm"); ym = fac.index.to_numpy()
P6 = pd.read_excel(DATA, sheet_name="P6", header=2).set_index("yyyymm").to_numpy(float) - fac["RF"].to_numpy()[:, None]
def grs(R, F):
    T_, n = R.shape; K_ = F.shape[1]; X = np.column_stack([np.ones(T_), F]); B = np.linalg.lstsq(X, R, rcond=None)[0]; E = R - X @ B; a = B[0]
    S = E.T @ E / (T_ - K_ - 1); mu = F.mean(0); Om = np.atleast_2d(np.cov(F.T, ddof=1))
    Jv = (T_ - n - K_) / n * (a @ np.linalg.solve(S, a)) / (1 + mu @ np.linalg.solve(Om, mu)); return Jv, 1 - stats.f.cdf(Jv, n, T_ - n - K_), np.abs(a).mean()
for (a_, b_), k in [((196701, 199512), "Early"), ((199601, 202512), "Late")]:
    m = (ym >= a_) & (ym <= b_)
    for cols, km in [(["Mkt-RF", "SMB", "HML"], "Ff"), (["Mkt-RF", "SMB", "HML", "RMW", "CMA"], "Ffive")]:
        Jv, pv, aa = grs(P6[m], fac.loc[m, cols].to_numpy())
        put(f"b{km}{k}", Jv); put(f"b{km}{k}P", pv, "{:.3f}"); put(f"b{km}{k}Aa", 100 * aa, "{:.1f}")
    put(f"bN{k}", int(m.sum()), "{:d}")
Ff = fac[["Mkt-RF", "SMB", "HML"]].to_numpy(); X = np.column_stack([np.ones(len(Ff)), Ff]); Bq = np.linalg.lstsq(X, P6, rcond=None)[0]; Eq = P6 - X @ Bq
qa_ = Bq[0] @ np.linalg.solve(Eq.T @ Eq / (len(Ff) - 4), Bq[0]); mu_ = Ff.mean(0); qf_ = mu_ @ np.linalg.solve(np.cov(Ff.T), mu_)
put("bSrF", np.sqrt(12 * qf_)); put("bSrAll", np.sqrt(12 * (qf_ + qa_)))

# Part C: Zoo_Lab at 1%, and by publication year
z = pd.read_excel(DATA, sheet_name="Zoo_Lab", header=10).iloc[:, :13]; z = z[z.Acronym.notna()]
t_in = z["In-sample t"].astype(float); Mz = len(z)
put("cSingle", stats.norm.ppf(1 - 0.01 / 2)); put("cBonf", stats.norm.ppf(1 - 0.01 / (2 * Mz)))
put("cNSingle", int((t_in > stats.norm.ppf(0.995)).sum()), "{:d}"); put("cNBonf", int((t_in > stats.norm.ppf(1 - 0.01 / (2 * Mz))).sum()), "{:d}")
for sel, k in [(z.Year < 2005, "Old"), (z.Year >= 2005, "New")]:
    put(f"c{k}N", int(sel.sum()), "{:d}"); put(f"c{k}In", z.loc[sel, "In-sample mean"].astype(float).mean(), "{:.3f}")
    put(f"c{k}Pub", pd.to_numeric(z.loc[sel, "Post-pub. mean"], errors="coerce").mean(), "{:.3f}")
    put(f"c{k}Ratio", 100 * pd.to_numeric(z.loc[sel, "Post-pub. mean"], errors="coerce").mean() / z.loc[sel, "In-sample mean"].astype(float).mean(), "{:.0f}")

# Part D: spanning CMA on the other four FF5 factors
def span(y, X):
    T_ = len(y); Z = np.column_stack([np.ones(T_), X]); b = np.linalg.lstsq(Z, y, rcond=None)[0]; e = y - Z @ b
    se = np.sqrt(np.linalg.inv(Z.T @ Z)[0, 0] * e @ e / (T_ - Z.shape[1])); return 12 * b[0], b[0] / se, b[1:]
others = ["Mkt-RF", "SMB", "HML", "RMW"]
for (a_, b_), k in [((196701, 202512), "All"), ((196701, 199512), "Early"), ((199601, 202512), "Late")]:
    m = (ym >= a_) & (ym <= b_); al, t, b = span(fac.loc[m, "CMA"].to_numpy(), fac.loc[m, others].to_numpy())
    put(f"d{k}", al); put(f"d{k}T", t); put(f"d{k}Mean", 12 * fac.loc[m, "CMA"].mean())
    if k == "All":
        put("dBHml", b[2]); put("dBRmw", b[3])

# Part E: noise mining with 200 signals
rng = np.random.default_rng(20260226)
R75 = np.column_stack([pd.read_excel(DATA, sheet_name=s, header=2).set_index("yyyymm").to_numpy(float) for s in ["SBM25", "SOP25", "SINV25"]]) - fac["RF"].to_numpy()[:, None]
ins = ym <= 199912; M = 200; tin, tout = np.empty(M), np.empty(M)
for s in range(M):
    o = np.argsort(rng.random(R75.shape), axis=1)
    ls = np.take_along_axis(R75, o[:, -15:], 1).mean(1) - np.take_along_axis(R75, o[:, :15], 1).mean(1)
    for kk, arr in [(ins, tin), (~ins, tout)]:
        x = ls[kk]; arr[s] = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
b = int(np.argmax(tin)); put("eBest", tin[b]); put("eBestOut", tout[b]); put("eNsig", int((np.abs(tin) > 1.96).sum()), "{:d}")
pv = 2 * (1 - stats.norm.cdf(np.abs(tin))); put("eBonf", int((pv < 0.05 / M).sum()), "{:d}"); put("eExpected", 0.05 * M, "{:.0f}")
ps = np.sort(pv); cM2 = sum(1 / i for i in range(1, M + 1)); ok = ps <= np.arange(1, M + 1) * 0.05 / (M * cM2)
put("eBhy", int(np.max(np.nonzero(ok)[0]) + 1) if ok.any() else 0, "{:d}")

lines = ["% Generated by solve.py from week08_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:16s} {v}")
