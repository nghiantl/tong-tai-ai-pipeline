import argparse
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "SHA256SUMS.txt"
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt"}

def entries():
    return sorted(p for p in ROOT.iterdir() if p.is_file() and p != MANIFEST)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data, name):
    if Path(name).suffix.lower() in TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n")
    return data

def classify(data, name, expected):
    raw = digest(data)
    normalized = digest(canonical(data, name))
    if raw == expected:
        return "PASS", raw, normalized
    if normalized == expected:
        return "PASS_EOL_NORMALIZED", raw, normalized
    return "HASH_MISMATCH", raw, normalized

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    actual = {p.name: p.read_bytes() for p in entries()}
    if args.write:
        MANIFEST.write_bytes("".join(f"{digest(canonical(data, n))}  {n}\n" for n, data in actual.items()).encode("utf-8"))
        return 0
    expected = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([^/\\]+)", line)
        if not match or match[2] in expected:
            sys.exit("Invalid or duplicate manifest entry")
        expected[match[2]] = match[1]
    passed = 0
    failed = 0
    for n in sorted(actual.keys() | expected.keys()):
        if n not in actual or n not in expected:
            print(f"FAIL: {n}: {'MISSING' if n not in actual else 'UNREGISTERED'}")
            failed += 1
            continue
        status, raw, normalized = classify(actual[n], n, expected[n])
        if status.startswith("PASS"):
            passed += 1
            if status != "PASS":
                print(f"{status}: {n}")
        else:
            failed += 1
            print(f"FAIL: {n}: {status}\n  Expected: {expected[n]}\n  Actual: {raw}\n  LF: {normalized}")
            print("  Check git status and restore the approved version after backing up local edits; do not use --write to hide failures.")
    print(f"Documents: {passed}/{len(actual.keys() | expected.keys())} PASS")
    return int(bool(failed))

if __name__ == "__main__":
    sys.exit(main())
