"""Computes every number in the Week 4 problem set solutions from week04_data.xlsx (writes ../solution_numbers.tex)."""
import warnings
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import stats
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "week04_data.xlsx"
N = {}

def put(name, value, fmt="{:.2f}"):
    assert name.isalpha(), name
    N[name] = value if isinstance(value, str) else fmt.format(value)

def ols(y, X):
    X = np.column_stack([np.ones(len(y)), X]); XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y; return b, y - X @ b, XtX_inv, X

def nw_se(X, e, XtX_inv, L):
    xu = X * e[:, None]; meat = xu.T @ xu
    for l in range(1, L + 1):
        g = xu[l:].T @ xu[:-l]; meat += (1 - l / (L + 1)) * (g + g.T)
    n, k = X.shape; return np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv) * n / (n - k))

def r2(y, e):
    return 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))

# Q1 by hand
rho, T, corr, se_, sv = 0.95, 60, -0.9, 0.18, 0.15
gam = corr * se_ / sv; brho = -(1 + 3 * rho) / T; bb = gam * brho
put("qOneGam", gam, "{:.2f}"); put("qOneBrho", brho, "{:.4f}"); put("qOneBias", bb, "{:.4f}"); put("qOneCorr", 0.10 - bb, "{:.4f}")
put("qOneRos", 100 * (1 - 0.4210 / 0.4180)); 
cer_m = 0.008 - 1.5 * 0.04 ** 2; cer_b = 0.0075 - 1.5 * 0.042 ** 2
put("qOneCerM", 1200 * cer_m); put("qOneCerB", 1200 * cer_b); put("qOneCerG", 1200 * (cer_m - cer_b))

# Annual data
ga = pd.read_excel(DATA, sheet_name="GW_Annual", header=1)
ga["prem"] = np.log1p(ga.ret) - np.log1p(ga.Rfree); ga["dp"] = np.log(ga.d12) - np.log(ga.price); ga["ep"] = np.log(ga.e12) - np.log(ga.price)

def oos_annual(x, start_origin):
    yrs = ga.yyyy.to_numpy(); r = ga.prem.to_numpy(); xs = ga[x].to_numpy()
    yy, fm, fh = [], [], []
    for t in range(len(yrs) - 1):
        if yrs[t] < start_origin:
            continue
        Xtr, ytr = xs[:t], r[1:t + 1]                    # pairs (x_s, r_{s+1}) with s+1 <= t
        b, _, _, _ = ols(ytr, Xtr)
        fm.append(b[0] + b[1] * xs[t]); fh.append(ytr.mean()); yy.append(r[t + 1])
    yy, fm, fh = map(np.array, (yy, fm, fh))
    return 100 * (1 - ((yy - fm) ** 2).sum() / ((yy - fh) ** 2).sum()), len(yy)

v, n = oos_annual("dp", 1946); put("qTwoDp", v); put("qTwoN", n, "{:d}")
v, n = oos_annual("dp", 1964); put("qTwoDpLate", v); put("qTwoNLate", n, "{:d}")
v, n = oos_annual("ep", 1946); put("qTwoEp", v)
b, e, _, _ = ols(ga.prem.to_numpy()[1:], ga.ep.to_numpy()[:-1]); put("qTwoEpB", b[1], "{:.4f}"); put("qTwoEpRsq", 100 * r2(ga.prem.to_numpy()[1:], e))

# Monthly predictors
gm = pd.read_excel(DATA, sheet_name="GW_Monthly", header=1)
D = pd.DataFrame({"yyyymm": gm.yyyymm.astype(int), "prem": np.log1p(gm.ret) - np.log1p(gm.Rfree),
                  "dp": np.log(gm.d12) - np.log(gm.price), "ep": np.log(gm.e12) - np.log(gm.price), "tbl": gm.tbl,
                  "tms": gm.lty - gm.tbl})
D["y"] = D.prem.shift(-1)
S = D[(D.yyyymm >= 192701) & D.y.notna()].reset_index(drop=True)

def stambaugh(x):
    y_, x_ = S.y.to_numpy(), S[x].to_numpy()
    b, e, XtXi, X = ols(y_, x_); t = b[1] / nw_se(X, e, XtXi, 12)[1]
    bx, v, _, _ = ols(x_[1:], x_[:-1]); ea = e[:-1]
    g = np.cov(ea, v)[0, 1] / np.var(v, ddof=1); c = np.corrcoef(ea, v)[0, 1]
    bias = g * (-(1 + 3 * bx[1]) / len(y_))
    return b[1], t, bx[1], c, g, bias, b[1] - bias

for x, k in [("ep", "Ep"), ("tms", "Tms")]:
    b1, t, rh, c, g, bias, bc = stambaugh(x)
    put(f"qThree{k}B", b1, "{:.4f}"); put(f"qThree{k}T", t); put(f"qThree{k}Rho", rh, "{:.4f}"); put(f"qThree{k}Corr", c)
    put(f"qThree{k}Gam", g, "{:.3f}"); put(f"qThree{k}Bias", bias, "{:.5f}"); put(f"qThree{k}BC", bc, "{:.4f}")
put("qThreeT", len(S), "{:,d}")

# Q4 long horizon 1950-2025 (annual), dp
A = ga[ga.yyyy >= 1950].reset_index(drop=True); ra, xa = A.prem.to_numpy(), A.dp.to_numpy()
def long_horizon(r, x, k):
    n = len(r); yk = np.array([r[t + 1:t + 1 + k].sum() for t in range(n - k)]); xk = x[:n - k]
    b, e, XtXi, X = ols(yk, xk); t_nw = b[1] / nw_se(X, e, XtXi, k)[1]
    e1 = r[1:] - r[1:].mean(); tt = np.arange(k - 1, n - 1)
    Z = np.column_stack([np.full(len(tt), float(k)), np.array([x[t - k + 1:t + 1].sum() for t in tt])])
    S_ = (Z * e1[tt][:, None]).T @ (Z * e1[tt][:, None]) / len(tt)
    Xk = np.column_stack([np.ones(len(xk)), xk]); Q = Xk.T @ Xk / len(xk)
    V = np.linalg.inv(Q) @ S_ @ np.linalg.inv(Q) / len(xk)
    return b[1], 100 * r2(yk, e), t_nw, b[1] / np.sqrt(V[1, 1]), len(yk)
for k, kk in [(1, "One"), (5, "Five")]:
    b1, rr, tn, th, n = long_horizon(ra, xa, k)
    put(f"qFourB{kk}", b1, "{:.3f}"); put(f"qFourR{kk}", rr, "{:.1f}"); put(f"qFourTnw{kk}", tn); put(f"qFourThod{kk}", th); put(f"qFourN{kk}", n, "{:d}")

# Q5 monthly OOS from 1965
def expanding(cols, start=196501):
    w = S[["yyyymm", "y"] + cols].dropna().reset_index(drop=True)
    tgt = (w.yyyymm // 100 * 12 + w.yyyymm % 100) + 1; s_idx = (start // 100) * 12 + start % 100
    yy, fm, fh = [], [], []
    for i in range(len(w)):
        if tgt[i] < s_idx:
            continue
        tr = w.iloc[:i]; b = np.linalg.lstsq(np.column_stack([np.ones(len(tr)), tr[cols].to_numpy()]), tr.y.to_numpy(), rcond=None)[0]
        fm.append(b[0] + w.loc[i, cols].to_numpy() @ b[1:]); fh.append(tr.y.mean()); yy.append(w.y[i])
    return np.array(yy), np.array(fm), np.array(fh)
def ros_cw(yy, fm, fh):
    f = (yy - fh) ** 2 - ((yy - fm) ** 2 - (fh - fm) ** 2); t = f.mean() / (f.std(ddof=1) / np.sqrt(len(f)))
    return 100 * (1 - ((yy - fm) ** 2).sum() / ((yy - fh) ** 2).sum()), 1 - stats.norm.cdf(t)
res = {c: expanding([c]) for c in ["dp", "ep", "tbl", "tms"]}
for c, k in [("dp", "Dp"), ("tbl", "Tbl")]:
    v, p = ros_cw(*res[c]); put(f"qFive{k}", v); put(f"qFive{k}P", p, "{:.3f}")
yy, _, fh = res["dp"]; comb = np.mean([res[c][1] for c in res], axis=0)
v, p = ros_cw(yy, comb, fh); put("qFiveComb", v); put("qFiveCombP", p, "{:.3f}"); put("qFiveN", len(yy), "{:d}")

lines = ["% Generated by solve.py from week04_data.xlsx. Do not edit by hand."] + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(N.items())]
(HERE.parent / "solution_numbers.tex").write_text("\n".join(lines) + "\n")
for k, v in sorted(N.items()):
    print(f"{k:16s} {v}")
