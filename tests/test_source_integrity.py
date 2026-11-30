import hashlib
from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[1]
class SourceIntegrityTests(unittest.TestCase):
    def test_original_sources(self):
        for path, size, digest in [("story/Phase-1/phase-1.txt",29665,"c84150dd445d386b862580c781d5bc59ef3a24ccda08457de35ecc9a5bc96a0e"),("bible/Phase-2/phase-2.txt",16772,"b3bb1a0c39f155dfa433f6795d6d1808bd18049e429f85152f7f35444971f467")]:
            raw = (ROOT / path).read_bytes()
            self.assertEqual(len(raw), size)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
            self.assertEqual(raw.replace(b"\r\n",b"\n"), (ROOT / path.replace(".txt",".extracted.txt")).read_bytes().replace(b"\r\n",b"\n"))
