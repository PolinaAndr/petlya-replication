
from fit import *

src = np.load(sys.argv[2])
rows = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
dates = src["dates"]
streams = {k: src[k] for k in set(r["reg"] for r in rows)}
lo = max(x[0] for x in streams.values())
hi = min(x[-1] for x in streams.values())
order = sorted(streams, key=lambda k: (len(streams[k]), k))
swap = {k: order[i ^ 1] for i, k in enumerate(order)}

def fetch(v, x, r):
    a = x - 10800
    b = x + round(r["T"] * 3600)
    return (v[np.searchsorted(v, a) : np.searchsorted(v, b, side="right")] - x) / 3600

sample = []
for r, x in zip(rows, dates):
    if x - 10800 - 604800 < lo or x + r["T"] * 3600 + 604800 > hi:
        continue
    z = fetch(streams[r["reg"]], x, r)
    if len(z) != len(r["fe"]) or not np.allclose(z, r["fe"], atol=1.0e-6, rtol=0):
        continue
    sample.append((r, x))
print(len(sample), flush=True)
d = {}
for label, change, delta in [
    ("observed", False, 0),
    ("before", False, -604800),
    ("after", False, 604800),
    ("swap", True, 0),
]:
    group = []
    for r, x in sample:
        reg = r["reg"]
        f = fetch(streams[swap[reg] if change else reg], x + delta, r)
        group.append(prepare(dict(r, fe=f), 6))
    result = fit(group, 3)
    print(label, result["coef"], result["converged"], flush=True)
    d[label] = result
save("matched", d)
