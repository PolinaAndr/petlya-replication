import json, sys
import numpy as np
from scipy.stats import norm

def bc_interval(boot, point, alpha=0.05):
    boot = np.asarray(boot, float)
    z0 = norm.ppf(np.mean(boot <= point))
    za = norm.ppf([alpha / 2, 1 - alpha / 2])
    q = norm.cdf(2 * z0 + za)
    return np.quantile(boot, q)

def main(boot_path, groups_path, out_path):
    boot = json.load(open(boot_path))
    groups = json.load(open(groups_path))
    point = groups["full"]
    rows = [("parameter", "point", "perc_lo", "perc_hi", "bc_lo", "bc_hi")]
    for k, est in point.items():
        try:
            series = [b[k] for b in boot if k in b]
            if len(series) < 50:
                continue
            perc = np.quantile(series, [0.025, 0.975])
            bc = bc_interval(series, est)
            rows.append((k, est, perc[0], perc[1], bc[0], bc[1]))
        except Exception:
            continue
    with open(out_path, "w") as f:
        for r in rows:
            f.write(",".join(map(str, r)) + "\n")
    print(f"Wrote {len(rows)-1} parameters to {out_path}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
