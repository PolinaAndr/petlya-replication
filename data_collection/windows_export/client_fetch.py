import argparse, json
from pathlib import Path
import urllib.request

def fetch(url, token, out_path):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as r, out_path.open("wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk: break
            f.write(chunk)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True, help="корень сервера, e.g. http://host:8443")
    ap.add_argument("--token", required=True)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    manifest_local = args.out / "MANIFEST.json"
    fetch(args.url.rstrip("/") + "/MANIFEST.json", args.token, manifest_local)
    manifest = json.loads(manifest_local.read_text(encoding="utf-8"))
    for item in manifest:
        rel = item["file"].replace("\\", "/")
        target = args.out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            print(f"skip {rel}"); continue
        print(f"get  {rel}")
        fetch(args.url.rstrip("/") + "/" + rel, args.token, target)
    print(f"Done. Release copied to {args.out}")

if __name__ == "__main__":
    main()
