
import os

for v in [
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "OMP_NUM_THREADS",
]:
    os.environ[v] = "1"
import numpy as np
import pickle, sys, json
from pathlib import Path
from scipy.linalg import solve
from scipy.optimize import minimize

fields = ["pub_pure", "pub_auth_mention", "auth", "fe"]

def state(a, t, tau):
    if not len(a):
        return np.zeros(len(t))
    x = np.sort(a)
    w = np.ones(len(x) + 1)
    w[0] = 0
    for i, d in enumerate(np.exp(-np.diff(x) / tau)):
        w[i + 2] = 1 + w[i + 1] * d
    j = np.searchsorted(x, t)
    return w[j] * np.exp(-np.maximum(0, t - x[j - 1]) / tau)

def feature(a, t, tau):
    x, y, z = [state(s, t, tau) for s in a[:3]]
    return np.column_stack((x, y, z, x * z, y * z, x * y))

def prepare(r, tau, adaptive=0):
    a = [r[k] for k in fields]
    T = r["T"]
    grid = feature(a, np.linspace(0, T, 30), tau)
    weights = np.full(30, T / 29)
    if adaptive:
        u, v = np.polynomial.legendre.leggauss(adaptive)
        h = np.unique(np.r_[0.0, T, a[0], a[1], a[2]])
        h = h[(h >= 0) & (h <= T)]
        pieces = np.ceil(np.diff(h) / min(tau, 6)).astype(int)
        dt = np.repeat(np.diff(h) / pieces, pieces)
        start = np.repeat(h[:-1], pieces) + dt * (
            np.arange(len(dt)) - np.repeat(np.cumsum(pieces) - pieces, pieces)
        )
        nodes = (start[:, None] + dt[:, None] * ((u + 1) / 2)).ravel()
        grid = feature(a, nodes, tau)
        weights = (dt[:, None] * (v / 2)).ravel()
        assert abs(weights.sum() - T) < 1.0e-6
    return (
        grid,
        weights,
        [feature(a, t, tau) for t in a],
        r["reg"],
        r["yr"],
        min([min(v, default=np.inf) for v in a[:3]]) < min(a[3], default=np.inf)
        or not len(a[3]),
        int(np.argmin([min(v, default=np.inf) for v in a[:3]])),
    )

def fit(rows, t, regional=False, counts=None, cap=False):
    p = 6 if t == 3 else 3
    if counts is None:
        counts = np.ones(len(rows))
    sel = np.where(counts > 0)[0]
    rows = [rows[i] for i in sel]
    counts = counts[sel]
    m = len(rows)
    reg = np.arange(m) if regional else np.array([r[3] for r in rows])
    yr = np.array([r[4] for r in rows])
    D = np.column_stack(
        [np.ones(m), *[v == k for v in (yr, reg) for k in np.unique(v)[1:]]]
    )
    X = np.ascontiguousarray(np.vstack([r[0] for r in rows])[:, :p])
    lengths = np.array([len(r[1]) for r in rows])
    starts = np.r_[0, np.cumsum(lengths)[:-1]]
    W = np.repeat(counts, lengths) * np.concatenate([r[1] for r in rows])
    E = np.ascontiguousarray(np.vstack([r[2][t] for r in rows])[:, :p])
    n = np.array([len(r[2][t]) for r in rows])
    idx = np.repeat(np.arange(m), n)
    total = np.r_[counts[idx] @ E, (n * counts) @ D]
    b = np.zeros(len(total))
    b[p] = np.log(max(1.0e-5, (n @ counts) / W.sum()))
    ridge = np.full(len(b), 0.01)
    ridge[: p + 1] = 0
    lo = np.r_[[-15] * 3, [-10] * (p - 3), -20, [-10] * (len(b) - p - 1)]
    hi = np.r_[[15] * 3, [10] * (p - 3), 15, [10] * (len(b) - p - 1)]

    def calc(b, hess=False, clipped=False):
        off = D @ b[p:]
        l = X @ b[:p] + np.repeat(off, lengths)
        inside = (l >= -30) & (l <= 15)
        if not clipped and l.max() > 600:
            return np.inf, None
        mass = W * np.exp(np.clip(l, -30, 15) if clipped else l)
        val = mass.sum() - total @ b + 0.5 * ridge @ (b * b)
        if clipped:
            mass *= inside
        integ = np.add.reduceat(mass, starts)
        g = np.r_[mass @ X, integ @ D] - total + ridge * b
        if clipped:
            e = E @ b[:p] + off[idx]
            mask = (e < -30) | (e > 15)
            if mask.any():
                ids = idx[mask]
                w = counts[ids]
                a = e[mask]
                val += w @ (a - np.clip(a, -30, 15))
                g += np.r_[w @ E[mask], np.bincount(ids, weights=w, minlength=m) @ D]
        if not hess:
            return val, g
        z = X * mass[:, None]
        cross = np.add.reduceat(z, starts, axis=0).T @ D
        H = np.block(
            [[X.T @ z, cross], [cross.T, D.T @ (D * integ[:, None])]]
        ) + np.diag(ridge)
        return val, g, H

    def project(b, g):
        return ((b <= lo + 1e-8) & (g > 0)) | ((b >= hi - 1e-8) & (g < 0))

    def run(b, clipped):
        for it in range(100):
            val, g, H = calc(b, True, clipped)
            active = project(b, g)
            for _ in range(len(b)):
                free = ~active
                d = np.zeros(len(b))
                d[free] = solve(H[np.ix_(free, free)], -g[free], assume_a="pos")
                extra = ((b <= lo + 1e-8) & (d < 0)) | ((b >= hi - 1e-8) & (d > 0))
                if not extra.any():
                    break
                active |= extra
            dec = -d @ g
            if dec < 1.0e-7 and np.all(active == project(b, g)):
                return b, it
            s = 1.0
            for j in range(42):
                c = np.clip(b + s * d, lo, hi)
                if (c - b) @ g < 0 and calc(c, False, clipped)[0] <= val + 0.01 * (
                    (c - b) @ g
                ):
                    break
                s *= 0.5
            else:
                break
            b = c
        return b, 100

    b, it = run(b, False)

    def capped(b):
        o = D @ b[p:]
        le = E @ b[:p] + o[idx]
        lg = X @ b[:p] + np.repeat(o, lengths)
        return [int(np.sum((a < -30) | (a > 15))) for a in [le, lg]]

    if cap and any(capped(b)):
        b, it = run(b, True)
    val, g, H = calc(b, True, cap)
    free = ~project(b, g)
    inv = np.zeros_like(H)
    inv[np.ix_(free, free)] = np.linalg.inv(H[np.ix_(free, free)])
    dec = float(g @ inv @ g)
    return dict(
        n=int(counts.sum()),
        events=int(n @ counts),
        coef=b[:p].tolist(),
        se=np.sqrt(np.maximum(0, inv.diagonal()[:p])).tolist(),
        nll=float(val),
        decrement=dec,
        converged=bool(dec < 1.0e-6),
        caps=capped(b),
        bound=np.flatnonzero(~free).tolist(),
        rank=int(np.linalg.matrix_rank(H)),
        dim=len(b),
    )

def save(name, v):
    Path(name + ".json").write_text(json.dumps(v, indent=1))

if __name__ == "__main__":
    data = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
    order = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    prefix = "order" + str(order) + "_"
    rows = [prepare(r, 6.0, order) for r in data]
    early = [r for r in rows if r[5]]
    print(len(rows), len(early))
    for k, s in [("full", rows), ("early", early)]:
        res = [fit(s, t) for t in range(4)]
        save(prefix + k, res)
        print(k, res[-1])
    regions = {}
    for reg in sorted(set(r[3] for r in rows)):
        s = [r for r in rows if r[3] == reg]
        if len(s) < 60:
            continue
        regions[reg] = [fit(s, t, True) for t in range(4)]
        print(reg, [d["decrement"] for d in regions[reg]])
        save(prefix + "regions", regions)
