import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import shutil

SCRIPT = Path(__file__).resolve().parents[1] / "production/Phase-3.A/validate-documents.py"
spec = importlib.util.spec_from_file_location("validator", SCRIPT)
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class ChecksumTests(unittest.TestCase):
    def test_lf(self):
        self.assertEqual(v.classify(b"a\nb\n", "a.json", v.digest(b"a\nb\n"))[0], "PASS")
    def test_crlf(self):
        self.assertEqual(v.classify(b"a\r\nb\r\n", "a.py", v.digest(b"a\nb\n"))[0], "PASS_EOL_NORMALIZED")
    def test_content_change(self):
        self.assertEqual(v.classify(b"a\r\nc\r\n", "a.py", v.digest(b"a\nb\n"))[0], "HASH_MISMATCH")
    def test_binary_strict(self):
        self.assertEqual(v.classify(b"a\r\n", "a.png", v.digest(b"a\n"))[0], "HASH_MISMATCH")
    def test_lone_cr(self):
        self.assertEqual(v.classify(b"a\r", "a.md", v.digest(b"a\n"))[0], "HASH_MISMATCH")
    def test_real_checkout_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "docs"
            shutil.copytree(SCRIPT.parent, root)
            for name in ("asset-registry.json", "validate-assets.py"):
                p = root / name
                p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            cmd = [sys.executable, str(root / SCRIPT.name)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            count = len((root / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines())
            self.assertIn(f"Documents: {count}/{count} PASS", result.stdout)
            p = root / "asset-registry.json"
            p.write_bytes(p.read_bytes() + b"changed")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HASH_MISMATCH", result.stdout)

if __name__ == "__main__":
    unittest.main()
