from fit import *

data = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
rows = [prepare(r, 6.0) for r in data]
early = [r for r in rows if r[5]]
sub = {str(y): [r for r in rows if str(r[4]) == str(y)] for y in range(2022, 2027)}
sub.update({"first" + str(i): [r for r in early if r[6] == i] for i in range(3)})
save("groups", {k: fit(s, 3) for k, s in sub.items()})
for k, s in [("early", early), ("full", rows)]:
    results = []
    for seed in [100, 200, 300, 400]:
        rng = np.random.default_rng(seed)
        for rep in range(60):
            c = np.bincount(rng.integers(0, len(s), len(s)), minlength=len(s))
            results.append(fit(s, 3, counts=c))
        save("boot_" + k, results)
        print(k, len(results), sum(r["converged"] for r in results))
