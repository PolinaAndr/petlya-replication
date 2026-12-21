
from fit import *
import ast, hashlib

base = Path(__file__).parent

def read(n):
    return json.loads((base / (n + ".json")).read_text())

for order in [0, 3, 5]:
    d = read(f"order{order}_regions")
    assert len(d) == 53
    for v in list(d.values()) + [
        read(f"order{order}_full"),
        read(f"order{order}_early"),
    ]:
        assert len(v) == 4 and all(x["converged"] and x["decrement"] < 1e-6 for x in v)
for f in ["early", "full"]:
    a = read("boot_" + f)
    b = read("internal_" + f)
    assert len(a) == len(b) == 240 and all(x["converged"] for x in a + sum(b, []))
    print(f, "negative marker x official", sum(v["coef"][4] < 0 for v in a))
for f in ["groups", "checks"]:
    assert all(x["converged"] for x in read(f).values())
orig = [
    r
    for p in (base / "historic").glob("ROBUST_boot_A_reg*.json")
    for r in json.loads(p.read_text())
]
print("archival negative", sum(r["eq_F:gamma_PA_A"] < 0 for r in orig), len(orig))
if len(sys.argv) > 1:
    path = Path(sys.argv[1])
    print(hashlib.sha256(path.read_bytes()).hexdigest())
    data = pickle.load(path.open("rb"))
    rows = [r for r in data if "pub_pure" in r]
    assert len(data) == 8571 and len(rows) == 7373
    keys = {(r["reg"] + "_" + str(r["yr"]), str(r["sid"])) for r in rows}
    assert len(keys) == 7373 and len(set(r["reg"] for r in rows)) == 76
    sample = read("../GigaChat/pairs")
    assert all((s["pack"], str(s["sid"])) in keys for s in sample)
    print("matched keys", len(sample))
    print(
        "outside original [0,T]",
        [
            (
                k,
                sum((r[k] < 0).sum() for r in rows),
                sum((r[k] > r["T"]).sum() for r in rows),
            )
            for k in fields
        ],
    )

    def aligned(r):
        pub = np.sort(np.r_[r["pub_pure"], r["pub_auth_mention"]])
        return len(pub) == len(r["pub"]) and np.allclose(
            pub, r["pub"], atol=1 / 3600, rtol=0
        )

    print("aligned at 1 second", sum(aligned(r) for r in rows))

    def early(r):
        return not len(r["fe"]) or min(
            min(r[k], default=np.inf) for k in fields[:3]
        ) < min(r["fe"])

    for f, s in [("full", rows), ("early", list(filter(early, rows)))]:
        assert [sum(len(r[k]) for r in s) for k in fields] == [
            v["events"] for v in read("order0_" + f)
        ]
        print(f, len(s), [v["events"] for v in read("order0_" + f)])
    tree = ast.parse((base / "historic/pipe_final.py").read_text())
    fn = next(
        x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "Shawk"
    )
    ctx = dict(np=np, BETA=1 / 6)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "old", "exec"), ctx)
    for r in rows[::73]:
        t = np.r_[r["fe"], np.linspace(0, r["T"], 30)]
        for k in fields[:3]:
            np.testing.assert_allclose(
                state(r[k], t, 6), ctx["Shawk"](r[k], t), rtol=1.0e-10, atol=1.0e-12
            )
    print("time features OK")
