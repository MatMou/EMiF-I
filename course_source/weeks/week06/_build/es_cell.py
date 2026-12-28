# Event-study tools written out by hand. R is a (days x industries) array of returns in percent, m the market return,
# j an array of industry columns and t an array of row indices of event day 0, one pair per event.

def market_model(R, m, j, t, est=(-250, -31), win=(-10, 10)):
    """Market-model abnormal returns for each event, estimated by OLS over the estimation window."""
    ei = t[:, None] + np.arange(est[0], est[1] + 1)
    y, x = R[ei, j[:, None]], m[ei]
    Te = ei.shape[1]
    xm, ym = x.mean(1), y.mean(1)
    sxx = ((x - xm[:, None]) ** 2).sum(1)
    b = ((x - xm[:, None]) * (y - ym[:, None])).sum(1) / sxx
    a = ym - b * xm
    e = y - a[:, None] - b[:, None] * x
    s = np.sqrt((e ** 2).sum(1) / (Te - 2))
    wi = t[:, None] + np.arange(win[0], win[1] + 1)
    ar = R[wi, j[:, None]] - a[:, None] - b[:, None] * m[wi]
    c2 = 1 + 1 / Te + (m[wi] - xm[:, None]) ** 2 / sxx[:, None]     # prediction-error factor for each event day
    return {"ar": ar, "s": s, "c2": c2, "alpha": a, "beta": b, "resid": e / s[:, None], "Te": Te, "taus": np.arange(win[0], win[1] + 1)}

def window_sums(mm, lo, hi):
    """CAR over [lo, hi] and its standardised version (each CAR divided by its own estimated standard deviation)."""
    k = (mm["taus"] >= lo) & (mm["taus"] <= hi)
    car = mm["ar"][:, k].sum(1)
    scar = car / (mm["s"] * np.sqrt(mm["c2"][:, k].sum(1)))
    return car, scar

def test_stats(mm, lo, hi):
    """Cross-sectional t, Patell Z, BMP t and the Kolari-Pynnonen adjusted BMP t for the mean CAR over [lo, hi]."""
    car, scar = window_sums(mm, lo, hi)
    n, Te = len(car), mm["Te"]
    t_cs = car.mean() / (car.std(ddof=1) / np.sqrt(n))
    z_patell = scar.sum() / np.sqrt(n * (Te - 2) / (Te - 4))
    t_bmp = scar.mean() / (scar.std(ddof=1) / np.sqrt(n))
    C = np.corrcoef(mm["resid"]); rbar = (C.sum() - n) / (n * (n - 1))
    t_kp = t_bmp * np.sqrt((1 - rbar) / (1 + (n - 1) * rbar))
    return {"CS": t_cs, "Patell": z_patell, "BMP": t_bmp, "KP": t_kp, "rbar": rbar, "mean_car": car.mean()}
