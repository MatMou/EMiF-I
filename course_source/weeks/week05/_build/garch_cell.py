# GARCH-family models written out by hand. Returns r are in percent; the mean is a constant mu.
# Every model returns the conditional variance series sigma2[t] = Var(r_t | information up to t-1).
from scipy.signal import lfilter
from scipy.optimize import minimize
from scipy.special import gammaln

def backcast(eps, tau=75, lam=0.94):
    """Pre-sample variance: exponentially weighted mean of the first 75 squared residuals (the default of the arch package)."""
    tau = min(tau, len(eps)); w = lam ** np.arange(tau); w /= w.sum()
    return np.sum(w * eps[:tau] ** 2)

def garch_var(eps, omega, alpha, beta, gamma=0.0, bc=None):
    """GARCH(1,1) or GJR-GARCH(1,1): sigma2_t = omega + (alpha + gamma*1[eps_{t-1}<0]) eps_{t-1}^2 + beta sigma2_{t-1}.
    Pre-sample squared residual and variance are set to the backcast."""
    bc = backcast(eps) if bc is None else bc
    shock = (alpha + gamma * (eps < 0)) * eps ** 2
    x = omega + np.concatenate([[(alpha + 0.5 * gamma) * bc + beta * bc], shock[:-1]])
    return lfilter([1.0], [1.0, -beta], x)

def egarch_var(eps, omega, alpha, gamma, beta, bc=None):
    """EGARCH(1,1) of Nelson (1991): ln sigma2_t = omega + alpha(|z|-E|z|) + gamma z + beta ln sigma2_{t-1}, z = eps/sigma."""
    bc = backcast(eps) if bc is None else bc
    n = len(eps); ls = np.empty(n); ls[0] = omega + beta * np.log(bc); Ez = np.sqrt(2 / np.pi)
    for t in range(1, n):
        z = eps[t - 1] / np.exp(0.5 * min(ls[t - 1], 50.0))
        ls[t] = omega + alpha * (abs(z) - Ez) + gamma * z + beta * ls[t - 1]
    return np.exp(ls)

def loglik(eps, s2, dist="normal", nu=None):
    if dist == "normal":
        return -0.5 * np.sum(np.log(2 * np.pi) + np.log(s2) + eps ** 2 / s2)
    c = gammaln((nu + 1) / 2) - gammaln(nu / 2) - 0.5 * np.log(np.pi * (nu - 2))
    return np.sum(c - 0.5 * np.log(s2) - (nu + 1) / 2 * np.log(1 + eps ** 2 / ((nu - 2) * s2)))

def fit(r, model="garch", dist="normal"):
    """Maximum likelihood. Parameters: mu, then model parameters, then nu for Student t."""
    v0 = np.var(r)
    if model == "garch":
        x0, bnds = [r.mean(), 0.05 * v0, 0.08, 0.90], [(None, None), (1e-8, None), (1e-8, 1), (1e-8, 1)]
    elif model == "gjr":
        x0, bnds = [r.mean(), 0.05 * v0, 0.03, 0.90, 0.08], [(None, None), (1e-8, None), (1e-8, 1), (1e-8, 1), (-1, 1)]
    else:
        x0, bnds = [r.mean(), 0.0, 0.15, -0.1, 0.97], [(None, None), (None, None), (None, None), (None, None), (-0.9999, 0.9999)]
    if dist == "t":
        x0, bnds = x0 + [8.0], bnds + [(2.05, 100)]
    def var_of(p):
        eps = r - p[0]
        if model == "garch":
            return eps, garch_var(eps, p[1], p[2], p[3])
        if model == "gjr":
            return eps, garch_var(eps, p[1], p[2], p[3], gamma=p[4])
        return eps, egarch_var(eps, p[1], p[2], p[3], p[4])
    def nll(p):
        if model == "garch" and p[2] + p[3] >= 0.9999: return 1e10
        if model == "gjr" and p[2] + p[3] + 0.5 * p[4] >= 0.9999: return 1e10
        if model == "gjr" and p[2] + p[4] < 0: return 1e10
        eps, s2 = var_of(p)
        if not np.all(np.isfinite(s2)) or np.any(s2 <= 0): return 1e10
        return -loglik(eps, s2, dist, p[-1] if dist == "t" else None)
    res = minimize(nll, x0, method="L-BFGS-B", bounds=bnds)
    res = minimize(nll, res.x, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-7, "fatol": 1e-7})
    eps, s2 = var_of(res.x)
    return {"params": res.x, "loglik": -res.fun, "sigma2": s2, "eps": eps}
