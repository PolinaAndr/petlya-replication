from fit import *

data = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
checks = {}
for tau in [3.0, 12.0]:
    rows = [prepare(r, tau) for r in data]
    for k, s in [("full", rows), ("early", [r for r in rows if r[5]])]:
        checks[k + str(int(tau))] = fit(s, 3)
rows = []
for r in data:
    a = prepare(r, 6.0)
    q = {**r, "fe": r["fe"][r["fe"] >= 0]}
    rows.append(prepare(q, 6.0)[:5] + a[5:])
for k, s in [("full", rows), ("early", [r for r in rows if r[5]])]:
    checks[k + "after"] = fit(s, 3)
save("checks", checks)
