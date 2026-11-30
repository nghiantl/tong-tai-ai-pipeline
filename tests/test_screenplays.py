import copy
import shutil
import importlib.util
import unittest
import tempfile
import json
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("screenplay",ROOT/"production/Phase-3.B/validate-screenplays.py")
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class ScreenplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=v.load(ROOT/"episodes/EP01/screenplay.json")
        cls.md=(ROOT/"episodes/EP01/screenplay.md").read_text(encoding="utf-8")
        cls.schema=v.load(v.HERE/"screenplay.schema.json")
        cls.bible=(ROOT/"bible/Phase-2/phase-2.txt").read_text(encoding="utf-8")
        cls.story=(ROOT/"story/Phase-1/phase-1.txt").read_text(encoding="utf-8")
    def check(self,d,md=None):
        return v.validate(d,v.render(d) if md is None else md,"EP01",self.schema,self.bible,self.story)
    def test_valid(self):
        self.assertEqual(self.check(self.d,self.md),[])
    def test_mutations(self):
        cases=[
            ("duration",lambda d:d.update(duration=179)),
            ("missing",lambda d:d.pop("hook")),
            ("extra",lambda d:d.update(extra=True)),
            ("type",lambda d:d.update(duration="180")),
            ("hook",lambda d:d["hook"].update(end=6)),
            ("count",lambda d:d["scenes"].pop()),
            ("gap",lambda d:d["scenes"][1].update(start=11)),
            ("overlap",lambda d:d["scenes"][1].update(start=9)),
            ("id",lambda d:d["scenes"][1].update(id=d["scenes"][0]["id"])),
            ("segment",lambda d:d["scenes"][0].update(segment=2)),
            ("location",lambda d:d["scenes"][0].update(location="LOC-99")),
            ("character",lambda d:d["scenes"][0]["cast"][0].update(character="CHAR-99")),
            ("wardrobe",lambda d:d["scenes"][0]["cast"][0].update(wardrobe="AN-0")),
            ("wrong owner",lambda d:d["scenes"][0]["cast"][0].update(wardrobe="MP-01")),
            ("prop",lambda d:d["scenes"][0]["props"].append("PROP-99")),
            ("duplicate prop",lambda d:d["scenes"][0]["props"].append("PROP-04")),
            ("speaker",lambda d:d["scenes"][0]["dialogue"][0].update(speaker="CHAR-08")),
            ("timing",lambda d:d["scenes"][0]["dialogue"][0].update(end=11)),
            ("speech",lambda d:d["scenes"][0]["dialogue"][0].update(end=1)),
            ("closing",lambda d:d["scenes"][-1].update(transition="cut")),
            ("title",lambda d:d.update(title="wrong")),
            ("source",lambda d:d.update(source="wrong")),
            ("duplicate cast",lambda d:d["scenes"][0]["cast"].append(d["scenes"][0]["cast"][0])),
            ("overlap dialogue",lambda d:d["scenes"][0]["dialogue"].append(d["scenes"][0]["dialogue"][0])),
        ]
        for name,mutate in cases:
            with self.subTest(name=name):
                d=copy.deepcopy(self.d); mutate(d)
                errs=self.check(d)
                self.assertTrue(errs)
                self.assertFalse(any('/markdown:' in e for e in errs))
    def test_md_parity(self):
        for old,new in [("AN-01","AN-02"),("0–10s","0–9s"),("Nhạc nền","Nhạc khác"),("Chuyển: cut.","Chuyển: fade.")]:
            with self.subTest(old=old):
                self.assertTrue(self.check(self.d,self.md.replace(old,new,1)))
    def test_complete_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for rel in ["production/Phase-3.A/story-source-status.json","bible/Phase-2/phase-2.txt","story/Phase-1/phase-1.txt","episodes/EP01/screenplay.json","episodes/EP01/screenplay.md"]:
                dest=root/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/rel,dest)
            report=root/"report.json"
            with patch.object(v, "ROOT", root):
                self.assertEqual(v.main(["--all","--require-complete","--report",str(report)]),1)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["errors"],["require-complete: expected EP01–EP11"])
    def test_single(self):
        self.assertEqual(v.main(["--episode","EP01"]),0)

    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"report.json"
            self.assertEqual(v.main(["--episode","EP01","--report",str(path)]),0)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["status"],"PASS")
    def test_catalog(self):
        chars,locs,props=v.catalog(self.bible)
        self.assertEqual((len(chars),sum(map(len,chars.values())),len(locs),len(props)),(8,30,12,10))
    def test_duplicate_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"duplicate.json"
            path.write_text('{"a":1,"a":2}',encoding="utf-8")
            with self.assertRaises(ValueError): v.load(path)
