import struct,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"production/Phase-4.J"))
import runtime_dependency_audit as a

def fixture():
    b=bytearray(2048)
    def put(o,f,*v):struct.pack_into(f,b,o,*v)
    b[:2]=b"MZ";put(60,"<I",128);b[128:132]=b"PE\0\0"
    put(132,"<HH",0x8664,1);put(148,"<H",240)
    opt=152;put(opt,"<H",0x20b);put(opt+24,"<Q",0x140000000)
    put(opt+60,"<I",512);put(opt+108,"<I",16)
    put(opt+120,"<II",0x1000,40)
    put(opt+112+13*8,"<II",0x1080,64)
    sec=392;put(sec+8,"<IIII",1536,0x1000,1536,512)
    put(512,"<IIIII",1,0,0,0x1100,1)
    put(640,"<IIIIIIII",1,0x1120,0,0,0,0,0,0)
    b[768:781]=b"kernel32.dll\0"
    b[800:813]=b"vcruntime140"+b"\0"
    b[800:817]=b"vcruntime140.dll\0"
    return b

class DependencyTests(unittest.TestCase):
    def test_imports(self):
        r=a.parse_pe(fixture());self.assertEqual(r["imports"],["kernel32.dll"]);self.assertEqual(r["delay_imports"],["vcruntime140.dll"])
    def test_bad_mz(self):
        with self.assertRaises(ValueError):a.parse_pe(b"bad")
    def test_truncation(self):
        with self.assertRaises(ValueError):a.parse_pe(fixture()[:200])
    def test_wrong_arch(self):
        b=fixture();struct.pack_into("<H",b,132,0x14c)
        with self.assertRaises(ValueError):a.parse_pe(b)
    def test_wrong_magic(self):
        b=fixture();struct.pack_into("<H",b,152,0x10b)
        with self.assertRaises(ValueError):a.parse_pe(b)
    def test_invalid_rva(self):
        b=fixture();struct.pack_into("<I",b,524,0xffffff00)
        with self.assertRaises(ValueError):a.parse_pe(b)
    def test_missing_terminator(self):
        b=fixture();struct.pack_into("<I",b,152+124,20)
        with self.assertRaises(ValueError):a.parse_pe(b)
    def test_delay_attributes(self):
        b=fixture();struct.pack_into("<I",b,640,2)
        with self.assertRaises(ValueError):a.parse_pe(b)
    def test_classification(self):
        for n,k in [("kernel32.dll","system_candidate"),("api-ms-win-crt-runtime-l1-1-0.dll","system_candidate"),("vcruntime140.dll","msvc_runtime"),("libomp.dll","openmp_runtime"),("cudart64_12.dll","gpu_backend"),("vulkan-1.dll","gpu_backend"),("unknown.dll","unresolved"),("ggml.dll","bundled")]:
            self.assertEqual(a.classify(n,{"ggml.dll"}),k)
    def test_closure_and_cycle(self):
        def row(*names):return {"imports":list(names),"delay_imports":[]}
        edges,cli,server=a.graph({"sd-cli.exe":row("ggml.dll"),"ggml.dll":row("ggml.dll","kernel32.dll"),"sd-server.exe":row("ws2_32.dll")})
        self.assertEqual(cli["bundled"],["ggml.dll","sd-cli.exe"]);self.assertEqual(cli["external"],{"kernel32.dll":"system_candidate"});self.assertEqual(server["bundled"],["sd-server.exe"])
    def test_missing_cli(self):
        with self.assertRaises(ValueError):a.graph({})
if __name__=="__main__":unittest.main()
