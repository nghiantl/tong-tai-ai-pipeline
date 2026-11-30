import argparse
import hashlib
import json
from pathlib import Path
import sys

def validate(root, rows):
    failures = []
    for row in rows:
        path = root / row["path"]
        if not path.is_file():
            failures.append({"path": row["path"], "status": "MISSING"})
            continue
        try:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            failures.append({"path": row["path"], "status": "READ_ERROR", "error": str(exc)})
            continue
        if actual != row["sha256"]:
            failures.append({"path": row["path"], "status": "HASH_MISMATCH",
                             "expected": row["sha256"], "actual": actual})
    return {"total": len(rows), "pass": len(rows)-len(failures), "fail": failures}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    rows = json.loads(Path(__file__).with_name("asset-registry.json").read_text(encoding="utf-8"))
    if len(rows) != 204 or len({r["id"] for r in rows}) != 204 or len({r["path"] for r in rows}) != 204:
        sys.exit("Invalid registry: expected 204 unique IDs and paths")
    result = validate(args.root, rows)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["fail"]))

if __name__ == "__main__":
    sys.exit(main())
