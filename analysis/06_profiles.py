from pathlib import Path
import numpy as np, json, csv
from scipy.cluster.hierarchy import linkage, cut_tree, cophenet
from scipy.spatial.distance import pdist
from sklearn.metrics import silhouette_score, adjusted_rand_score
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

def read(n):
    return json.loads(Path(n + ".json").read_text())

names = read("names")
keys = sorted(read("order5_regions"))

def matrix(n):
    r = read("order" + str(n) + "_regions")
    assert set(keys) == set(r) and all(x["converged"] for a in r.values() for x in a)
    return np.array([sum([v["coef"] for v in r[k]], []) for k in keys])

def part(X, k):
    z = (X - X.mean(0)) / X.std(0)
    tree = linkage(z, "ward")
    labs = cut_tree(tree, n_clusters=k).ravel()
    return labs, silhouette_score(z, labs), cophenet(tree, pdist(z))[0]

X = matrix(5)
out = {}
for k in range(2, 7):
    labels, s, c = part(X, k)
    scores = []
    for i in range(len(X)):
        ix = np.arange(len(X)) != i
        scores.append(adjusted_rand_score(labels[ix], part(X[ix], k)[0]))
    out[k] = dict(
        s=s,
        c=c,
        sizes=np.bincount(labels).tolist(),
        loo=np.percentile(scores, [0, 25, 50, 75, 100]).tolist(),
        ari3=adjusted_rand_score(labels, part(matrix(3), k)[0]),
        ari0=adjusted_rand_score(labels, part(matrix(0), k)[0]),
    )
a = part(X, 2)[0]
b = part(X, 3)[0]
assert list(np.bincount(b)) == [42, 7, 4] and np.array_equal(a, b > 0)
out["groups"] = {}
for j in range(3):
    region = [names[k] for k, n in zip(keys, b) if n == j]
    out["groups"][j] = dict(
        names=sorted(region), median=np.median(X[b == j], axis=0).tolist()
    )
print(out[2], out[3])
for v in out["groups"].values():
    print(np.round(v["median"], 4))
Path("profiles.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
with open("profiles.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        ["Регион", "Уровень 2", "Уровень 3"]
        + [s + " → " + t for t in ["П₀", "П₁", "В", "Ф"] for s in ["П₀", "П₁", "В"]]
        + ["П₀ × В → Ф", "П₁ × В → Ф", "П₀ × П₁ → Ф"]
    )
    for i in sorted(range(len(X)), key=lambda i: (b[i], names[keys[i]])):
        w.writerow([names[keys[i]], a[i] + 1, b[i] + 1, *X[i]])
fig, axes = plt.subplots(1, 3, figsize=(11, 4), layout="constrained", sharey=True)
colors = ["#105a74", "#a25b13", "#993943"]
for ax, ix, title in zip(
    axes,
    [0, 8, 11],
    [
        "Паблики без маркера\nИнерция потока",
        "Официальные каналы\nИнерция потока",
        "Официальные каналы\nФедеральное внимание",
    ],
):
    for j in range(3):
        data = np.sort(X[b == j, ix])
        ax.scatter(
            data,
            2 - j + np.random.default_rng(411).uniform(-0.15, 0.15, len(data)),
            color=colors[j],
            s=22,
            alpha=0.57,
        )
        ax.plot(
            [np.median(data)] * 2, [2 - j - 0.24, 2 - j + 0.24], lw=3, color=colors[j]
        )
    ax.set_title(title, fontsize=11, color="#153853", weight="bold", pad=14)
    ax.set_ylim(-0.5, 2.5)
    ax.set_yticks(
        [2, 1, 0], ["I    42 региона", "II    7 регионов", "III    4 региона"]
    )
    ax.grid(axis="x", alpha=0.15)
    ax.axvline(0, color="#98a3ae", lw=0.8)
    ax.spines[:].set_visible(False)
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, pos: f"{x:g}".replace(".", ","))
    )
    ax.tick_params(length=0, pad=6)
    ax.set_xlabel("Коэффициент", labelpad=9)
fig.savefig("../figures/profiles.png", dpi=180, bbox_inches="tight")
