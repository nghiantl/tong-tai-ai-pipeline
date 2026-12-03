import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.J"))
import acquisition_metadata as a
class MetadataTests(unittest.TestCase):
    def setUp(self):
        s="95bb623"+"0"*33
        self.r={"tag_name":a.TAG,"draft":False,"html_url":a.BASE+"/releases/tag/"+a.TAG,"assets":[{"name":a.NAME,"browser_download_url":a.BASE+"/releases/download/"+a.TAG+"/"+a.NAME,"size":123,"digest":"sha256:"+"a"*64,"state":"uploaded"}]}
        self.c={"sha":s,"html_url":a.BASE+"/commit/"+s}
        self.t={"ref":"refs/tags/"+a.TAG,"object":{"type":"commit","sha":s}}
    def test_valid_metadata_still_denied(self):
        x=a.inspect(self.r,self.c,self.t)
        self.assertEqual(x["known_model_and_runtime_bytes"],4265146427)
        self.assertIsNone(x["total_download_bytes"])
        for k in ("rights_confirmed","download_authorized","inference_authorized","render_authorized"):self.assertIs(x[k],False)
    def test_wrong_asset(self):
        self.r["assets"][0]["name"]="cuda.zip"
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_missing_digest(self):
        self.r["assets"][0]["digest"]=None
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_wrong_tag_commit(self):
        self.t["object"]["sha"]="a"*40
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_annotated_tag_requires_review(self):
        self.t["object"]["type"]="tag"
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_wrong_url(self):
        self.r["assets"][0]["browser_download_url"]="https://example.org/asset.zip"
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_duplicate(self):
        self.r["assets"]*=2
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
    def test_size(self):
        self.r["assets"][0]["size"]=0
        with self.assertRaises(ValueError):a.inspect(self.r,self.c,self.t)
if __name__=="__main__":unittest.main()
