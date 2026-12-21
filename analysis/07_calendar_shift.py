
import numpy as np, sys, pickle, zlib, io, datetime as dt, collections
from pathlib import Path

class U(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ("collections", "defaultdict"):
            return collections.defaultdict
        if (module, name) == ("builtins", "list"):
            return list
        raise ValueError((module, name))

def buffers(src):
    if len(src) == 2:
        for path in src:
            with open(path, "rb") as f:
                yield U(f).load()
    else:
        z = zlib.decompressobj()
        buf = io.BytesIO()
        for line in open(src[0]):
            if line.strip() == "END":
                assert z.eof
                buf.seek(0)
                yield U(buf).load()
                z = zlib.decompressobj()
                buf = io.BytesIO()
            else:
                buf.write(z.decompress(bytes.fromhex(line)))

def calendar(src):
    times = collections.defaultdict(list)
    base = dt.datetime(2022, 1, 1, tzinfo=dt.timezone.utc)
    for data in buffers(src):
        for (reg, yr), items in data.items():
            for date, _ in items:
                try:
                    t = (dt.datetime.fromisoformat(date) - base).total_seconds()
                except:
                    continue
                times[reg].append(round(t))
        data.clear()
    return {k: np.sort(np.array(t)) for k, t in times.items()}

def recover(rows, times):
    out = []
    for r in rows:
        t = times[r["reg"]]
        f = np.rint(r["fe"] * 3600).astype(int)
        if len(f) < 3:
            out.append(-1)
            continue
        n = len(f) - 1
        ids = np.where(t[n:] - t[:-n] == f[-1] - f[0])[0]
        cand = set()
        for i in ids:
            x = t[i] - f[0]
            if abs(x / 3600 / 24 / 365.25 + 2022 - int(r["yr"]) - 0.5) > 0.52:
                continue
            if np.array_equal(t[i : i + len(f)], x + f):
                cand.add(x)
        out.append(next(iter(cand)) if len(cand) == 1 else -1)
    return np.array(out)

if __name__ == "__main__":
    times = calendar(sys.argv[3:])
    print(len(times), sum(map(len, times.values())), flush=True)
    rows = [r for r in pickle.load(open(sys.argv[1], "rb")) if "pub_pure" in r]
    dates = recover(rows, times)
    print(len(dates), sum(dates >= 0))
    np.savez(sys.argv[2], dates=dates, **times)
