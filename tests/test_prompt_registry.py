import importlib.util
import unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"production/Phase-3.E/build-prompt-packs.py"
spec=importlib.util.spec_from_file_location("prompt_builder",P)
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class PromptRegistryTests(unittest.TestCase):
    def setUp(self):self.rows=b.registry()
    def test_master_coverage(self):
        for owner in list(b.NAMES)+[f"LOC-{i:02d}" for i in range(1,13)]:
            self.assertEqual(b.pick(self.rows,owner,"MASTER")["owner"],owner)
    def test_missing_reference_rejected(self):
        with self.assertRaises(ValueError):b.pick(self.rows,"CHAR-99","MASTER")
    def test_duplicate_reference_rejected(self):
        row=next(r for r in self.rows if r["owner"]=="CHAR-01" and r["role"]=="MASTER")
        with self.assertRaises(ValueError):b.pick(self.rows+[row],"CHAR-01","MASTER")
    def test_expression_fallback(self):
        self.assertIsNone(b.emotion_ref(self.rows,"CHAR-01","unknown"))
        self.assertIsNone(b.emotion_ref(self.rows,"CHAR-01","dịu dàng"))
    def test_wardrobe(self):
        self.assertTrue(b.pick(self.rows,"CHAR-06","wardrobe","HT-04")["path"].endswith("HT-04-Ao-dai-tim.png"))
    def test_angles(self):
        for owner in b.NAMES:
            for needle in ("45","full-body"):self.assertEqual(b.pick(self.rows,owner,"angles",needle)["owner"],owner)

    def test_all_eight_character_emotions(self):
        cases=[("CHAR-01","lạnh lùng","01-cold.png"),("CHAR-02","hạnh phúc","EXP-06-happy.png"),("CHAR-03","mỉa mai","EXP-03-Mia-mai.png"),("CHAR-04","lo lắng","EXP-02-Lo-lang.png"),("CHAR-05","xúc động","EXP-04-Xuc-dong.png"),("CHAR-06","dịu dàng","EXP-01-Hien-hau.png"),("CHAR-07","tập trung","EXP-01-Nghiem-tuc.png"),("CHAR-08","tức giận","EXP-02-Tuc-gian.png")]
        for owner,label,filename in cases:
            with self.subTest(owner=owner,label=label):
                ref=b.emotion_ref(self.rows,owner,label)
                self.assertIsNotNone(ref)
                self.assertEqual(ref["owner"],owner)
                self.assertTrue(ref["path"].endswith(filename))
    def test_exact_labels_and_normalization(self):
        import unicodedata
        for label in ("unknown","không lạnh lùng","dịu dàng nhưng không lạnh","lạnh nhạt"):
            self.assertIsNone(b.emotion_ref(self.rows,"CHAR-01",label))
        self.assertEqual(b.emotion_ref(self.rows,"CHAR-01","  LẠNH   LÙNG "),b.emotion_ref(self.rows,"CHAR-01",unicodedata.normalize("NFD","lạnh lùng")))
    def test_candidate_and_ambiguity(self):
        row=next(r for r in self.rows if r["owner"]=="CHAR-01" and r["path"].endswith("01-cold.png"))
        self.assertIsNone(b.emotion_ref(self.rows+[row],"CHAR-01","lạnh lùng"))
        candidate=dict(row,path=row["path"].replace("01-cold.png","01-candidate-cold.png"))
        self.assertIsNone(b.emotion_ref([candidate],"CHAR-01","lạnh lùng"))
        self.assertEqual(b.emotion_ref(self.rows+[candidate],"CHAR-01","lạnh lùng")["id"],row["id"])
    def test_unknown_fallback_all_characters(self):
        for owner in b.NAMES:
            self.assertIsNone(b.emotion_ref(self.rows,owner,"unknown"))
