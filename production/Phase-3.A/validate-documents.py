import argparse
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "SHA256SUMS.txt"

def entries():
    return sorted(p for p in ROOT.iterdir() if p.is_file() and p != MANIFEST)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    actual = {p.name: digest(p) for p in entries()}
    if args.write:
        MANIFEST.write_bytes("".join(f"{h}  {n}\n" for n, h in actual.items()).encode("utf-8"))
        return 0
    expected = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([^/\\]+)", line)
        if not match or match[2] in expected:
            sys.exit("Invalid or duplicate manifest entry")
        expected[match[2]] = match[1]
    failed = sorted(n for n in actual.keys() | expected.keys() if actual.get(n) != expected.get(n))
    print(f"Documents: {len(actual)-sum(n in actual for n in failed)}/{len(actual)} PASS")
    for n in failed:
        print(f"FAIL: {n}")
    return int(bool(failed))

if __name__ == "__main__":
    sys.exit(main())
