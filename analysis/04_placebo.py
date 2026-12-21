
import sys, json, pickle, numpy as np
from pathlib import Path

src = np.load(sys.argv[2])
rows = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
reg = np.array([r["reg"] for r in rows])
dates = src["dates"]
labels = np.unique(reg)
days = 86400
streams = [src[k] for k in labels]

def analyze(shift, distinct=False):
    delta = days * shift
    starts = []
    for lab, v in zip(labels, streams):
        t = np.sort(dates[(reg == lab) & (dates >= 0)])
        t = t[(t - delta >= v[0]) & (t + delta + days <= v[-1])]
        if distinct:
            keep = []
            for x in t:
                if not keep or x >= keep[-1] + days:
                    keep.append(x)
            t = np.array(keep)
        starts.append(t)
    assert all(map(len, starts))
    values = np.full((len(labels), len(labels), 3), np.nan)
    for i, t in enumerate(starts):
        for j, v in enumerate(streams):
            a = t[(t - delta >= v[0]) & (t + delta + days <= v[-1])]
            if len(a) != len(t):
                continue
            for z, k in enumerate([-delta, 0, delta]):
                values[i, j, z] = np.mean(
                    np.searchsorted(v, a + k + days) - np.searchsorted(v, a + k)
                )
    lo = max(x[0] for x in streams)
    hi = min(x[-1] for x in streams)
    valid = (
        np.array([np.sum((v >= lo + delta) & (v <= hi - days - delta)) for v in starts])
        > 0
    )
    M = np.zeros((valid.sum(), valid.sum()))
    size = 0
    for i, t in enumerate([t for t, k in zip(starts, valid) if k]):
        a = t[(t >= lo + delta) & (t <= hi - days - delta)]
        size += len(a)
        for j, v in enumerate([v for v, k in zip(streams, valid) if k]):
            m = np.array(
                [
                    np.mean(
                        np.searchsorted(v, a + k + days) - np.searchsorted(v, a + k)
                    )
                    for k in [-delta, 0, delta]
                ]
            )
            M[i, j] = np.log1p(m[1]) - np.log1p((m[0] + m[2]) / 2)
    if len(M) < 3:
        raise ValueError((lo, hi))
    rng = np.random.default_rng(20261221)
    a = np.arange(len(M))
    null = []
    while len(null) < 9999:
        p = rng.permutation(a)
        if (p != a).all():
            null.append(M[a, p].mean())
    x = np.arange(len(labels))
    cal = values[x, x]
    return dict(
        shift=shift,
        unique=distinct,
        n=sum(map(len, starts)),
        regions=len(labels),
        means=cal.mean(0).tolist(),
        positive=int(sum(cal[:, 1] > cal[:, [0, 2]].mean(1))),
        common=[int(lo), int(hi)],
        matched=size,
        paired=len(M),
        obs=float(M.diagonal().mean()),
        null=np.quantile(null, [0.025, 0.5, 0.975]).tolist(),
        exceed=int(sum(null >= M.diagonal().mean())),
    )

stats = [analyze(7), analyze(14), analyze(7, True)]
print(stats)
Path("placebo.json").write_text(json.dumps(stats, indent=2))
