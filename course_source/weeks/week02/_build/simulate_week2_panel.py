"""Simulated CRSP- and Compustat-style panel for Week 2 of Empirical Methods in Finance I.

The market excess return and the risk-free rate are the real Fama-French series for 2000-2024.
Every firm's expected return is rf + beta * E[market excess return], with beta drawn independently
of size and of book-to-market. The true size premium and the true value premium are therefore zero.
Small, distressed firms are compensated for delisting risk in non-delisting months, so their expected
return including delisting losses equals that of every other firm with the same beta.

Usage: python simulate_week2_panel.py ff_monthly.csv sec_10k_2024.csv outdir
All code is plain functions; no classes.
"""
import sys
import numpy as np
import pandas as pd

SEED = 20260114
START, END = "2000-01", "2024-12"
N0, ENTRY_RATE = 520, 2.0
DISTRESS_ME = 40.0                     # $ million: below this a firm is "distressed"
H_PERF_DISTRESS, H_PERF_NORMAL = 0.06, 0.0008
H_MERGER = 0.0035
DLRET_PERF_MEAN, DLRET_PERF_SD = -0.40, 0.22
P_MISSING_PERF = 0.60
KAPPA = 0.06                           # return at 10-K filing per unit of book-equity news
ETA_SD = 0.30                          # sd of log book-equity news revealed at filing


def load_market(ff):
    """ff: DataFrame with columns month ('YYYY-MM'), Mkt-RF and RF in percent per month."""
    m = ff.copy()
    m["month"] = pd.PeriodIndex(m["month"], freq="M")
    m = m.set_index("month").loc[START:END]
    return (m["Mkt-RF"] / 100).to_numpy(), (m["RF"] / 100).to_numpy(), m.index


def lag_sampler(k, rng):
    """k: DataFrame of 10-K filings with columns filer_status and lag_days."""
    pools = {s: k.loc[k.filer_status == s, "lag_days"].to_numpy() for s in ("1-LAF", "2-ACC", "4-NON")}
    def draw(status):
        return int(rng.choice(pools[status]))
    return draw


def new_firms(n, rng, first_id):
    log_me = rng.normal(5.4, 1.5, n)                       # $ million
    price = np.exp(rng.normal(3.0, 0.7, n))
    nyse = (log_me > 6.0) & (rng.random(n) < 0.85)
    exch = np.where(nyse, 1, np.where(rng.random(n) < 0.2, 2, 3))
    return {
        "permno": np.arange(first_id, first_id + n) + 10000,
        "gvkey": np.arange(first_id, first_id + n) + 1000,
        "beta": np.clip(rng.normal(1.0, 0.3, n), 0.2, 2.0),
        "me": np.exp(log_me),
        "price": price,
        "exchcd": exch,
        "shrcd": np.where(rng.random(n) < 0.08, 12, np.where(rng.random(n) < 0.5, 10, 11)),
        "payer": rng.random(n) < (0.25 + 0.4 * (log_me > 6.0)),
        "yield": rng.uniform(0.01, 0.04, n),
        "bm_mean": rng.normal(-0.5, 0.5, n),
        "fyr": rng.choice(np.arange(1, 13), n, p=fyr_probs()),
        "alive": np.ones(n, bool),
    }


def fyr_probs():
    counts = np.array([139, 39, 170, 61, 45, 238, 56, 47, 228, 57, 35, 4623], float)
    return counts / counts.sum()


def concat_firms(a, b):
    return {k: np.concatenate([a[k], b[k]]) for k in a}


def simulate(ff, sec, seed=SEED):
    rng = np.random.default_rng(seed)
    mkt, rf, months = load_market(ff)
    draw_lag = lag_sampler(sec, rng)
    mu_mkt = mkt.mean()
    F = new_firms(N0, rng, 0)
    nid = N0
    monthly, delist, acct, truth = [], [], [], []
    pending = {}            # filing month index -> list of (firm index, eta)
    for t, mo in enumerate(months):
        # entries
        k = rng.poisson(ENTRY_RATE) if t > 0 else 0
        if k:
            F = concat_firms(F, new_firms(k, rng, nid)); nid += k
        idx = np.flatnonzero(F["alive"])
        beta, me, p0 = F["beta"][idx], F["me"][idx], F["price"][idx]
        sigma = 0.045 + 0.11 / (1 + np.exp((np.log(me) - 4.5)))
        z = rng.standard_t(5, len(idx)) / np.sqrt(5 / 3)
        base = rf[t] + beta * mu_mkt                       # expected simple return
        distressed = me < DISTRESS_ME
        h_perf = np.where(distressed, H_PERF_DISTRESS, H_PERF_NORMAL)
        # compensation so that E[(1+r)(1+dl)] - 1 = base including expected delisting losses
        e_dl = h_perf * DLRET_PERF_MEAN
        comp = (1 + base) / (1 + e_dl) - 1 - base
        r = base + comp + beta * (mkt[t] - mu_mkt) + sigma * z
        # filing-month news
        for (j, eta) in pending.pop(t, []):
            pos = np.searchsorted(idx, j)
            if pos < len(idx) and idx[pos] == j:
                r[pos] += KAPPA * eta / ETA_SD
        r = np.maximum(r, -0.9)
        # dividends and prices
        pay = F["payer"][idx] & ((t % 3) == 2)
        div = np.where(pay, F["yield"][idx] / 4 * p0, 0.0)
        p1 = p0 * (1 + r) - div
        p1 = np.maximum(p1, 0.05)
        r = (p1 + div) / p0 - 1
        # splits
        split = np.ones(len(idx))
        up = (p1 > 120) & (rng.random(len(idx)) < 0.3)
        down = (p1 < 1.0) & (rng.random(len(idx)) < 0.15)
        split[up], split[down] = 2.0, 0.1
        p1_raw = p1 / split
        me1 = me * (1 + r) - me * div / p0
        me1 = np.maximum(me1, 0.5)
        shrout = me1 / p1_raw * 1000                         # thousands of shares
        # exits
        u = rng.random(len(idx))
        perf = u < h_perf
        merge = (~perf) & (u < h_perf + H_MERGER)
        dl = np.full(len(idx), np.nan); dlcode = np.zeros(len(idx), int)
        n_perf = perf.sum()
        dl[perf] = np.clip(rng.normal(DLRET_PERF_MEAN, DLRET_PERF_SD, n_perf), -1.0, 0.5)
        dlcode[perf] = rng.choice([550, 552, 560, 561, 574, 580, 584], n_perf)
        dl[merge] = rng.normal(base[merge], 0.04)
        dlcode[merge] = rng.choice([231, 233, 241, 331], merge.sum())
        # record month
        neg_price = (me1 < 50) & (rng.random(len(idx)) < 0.04)
        prc_rec = np.where(neg_price, -p1_raw, p1_raw)
        monthly.append(pd.DataFrame({
            "permno": F["permno"][idx], "month": str(mo), "exchcd": F["exchcd"][idx], "shrcd": F["shrcd"][idx],
            "prc": prc_rec, "shrout": shrout, "div": div, "split_factor": split, "true_ret": r,
            "beta": beta, "me_true": me1}))
        out = perf | merge
        if out.any():
            miss = perf & (rng.random(len(idx)) < P_MISSING_PERF)
            delist.append(pd.DataFrame({"permno": F["permno"][idx][out], "dlst_month": str(mo),
                                        "dlstcd": dlcode[out], "dlret_true": dl[out],
                                        "dlret": np.where(miss[out], np.nan, dl[out])}))
        # fiscal year ends this month: book equity and filing lag
        fye = F["fyr"][idx] == mo.month
        for pos in np.flatnonzero(fye & ~out):
            j = idx[pos]
            eta = rng.normal(0, ETA_SD)
            be = me1[pos] * np.exp(F["bm_mean"][j] + rng.normal(0, 0.35) + eta)
            if me1[pos] < DISTRESS_ME and rng.random() < 0.15:
                be = -abs(be) * 0.3
            rank_status = "1-LAF" if me1[pos] > 700 else ("2-ACC" if me1[pos] > 150 else "4-NON")
            lag = draw_lag(rank_status)
            fdate = (mo.to_timestamp(how="end").normalize() + pd.Timedelta(days=lag))
            fm = pd.Period(fdate, freq="M")
            tf = t + (fm - mo).n
            pending.setdefault(tf, []).append((j, eta))
            acct.append((F["gvkey"][j], mo.to_timestamp(how="end").normalize(), int(F["fyr"][j]), be, fdate, eta))
        # update state
        F["me"][idx] = me1; F["price"][idx] = p1_raw
        F["alive"][idx[out]] = False
    m = pd.concat(monthly, ignore_index=True)
    d = pd.concat(delist, ignore_index=True)
    a = pd.DataFrame(acct, columns=["gvkey", "datadate", "fyr", "ceq", "filing_date", "eta"])
    link = pd.DataFrame({"gvkey": F["gvkey"], "permno": F["permno"]})
    first_last = m.groupby("permno")["month"].agg(["min", "max"]).reset_index()
    link = link.merge(first_last, on="permno")
    link["linkdt"] = pd.PeriodIndex(link["min"], freq="M").to_timestamp()
    link["linkenddt"] = pd.PeriodIndex(link["max"], freq="M").to_timestamp(how="end").normalize()
    link = link[["gvkey", "permno", "linkdt", "linkenddt"]]
    return m, d, a, link, rng


def add_vendor_returns(m, rng, n_errors=5):
    """Vendor-style return from recorded prices, with deliberate decimal-shift errors."""
    m = m.sort_values(["permno", "month"]).reset_index(drop=True)
    # inject errors: price recorded 100 times too large for one month
    cand = m.index[(m.groupby("permno").cumcount() > 2) & (m["prc"].abs() < 30)]
    err = rng.choice(cand, n_errors, replace=False)
    m["prc_err"] = False
    m.loc[err, "prc"] = m.loc[err, "prc"] * 100
    m.loc[err, "prc_err"] = True
    p = m["prc"].abs()
    p_lag = p.groupby(m["permno"]).shift(1)
    m["ret"] = (p * m["split_factor"] + m["div"]) / p_lag - 1
    return m


def main():
    ff_path, sec_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    ff = pd.read_csv(ff_path, dtype={"date": str})
    ff["month"] = ff["date"].str[:4] + "-" + ff["date"].str[4:]
    sec = pd.read_csv(sec_path)
    m, d, a, link, rng = simulate(ff, sec)
    m = add_vendor_returns(m, rng)
    m.to_csv(f"{out}/sim_monthly_full.csv", index=False)
    d.to_csv(f"{out}/sim_delist_full.csv", index=False)
    a.to_csv(f"{out}/sim_acct_full.csv", index=False)
    link.to_csv(f"{out}/sim_link.csv", index=False)
    print("monthly rows", len(m), "firms", m.permno.nunique(), "avg alive", round(m.groupby("month").size().mean(), 1))
    print("delistings", len(d), d.dlstcd.floordiv(100).value_counts().to_dict(), "missing dlret", int(d.dlret.isna().sum()))
    print("accounting rows", len(a), "negative BE", int((a.ceq < 0).sum()))
    print("vendor ret errors (|ret|>5):", int((m.ret.abs() > 5).sum()))


if __name__ == "__main__":
    main()
