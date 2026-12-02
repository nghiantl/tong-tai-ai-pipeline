"""Fixed geometric mouth indicator, no neural inference."""
from abc import ABC,abstractmethod
import lip_plan as p
class Adapter(ABC):
    @abstractmethod
    def command(self,ff,c,wav,enc,out):...
class MockAdapter(Adapter):
    neural=False
    id="tone-mouth-mock-v1"
    def command(self,ff,c,wav,enc,out):
        p.validate(c);p.check(enc in ("libx264","h264_qsv","h264_amf"),"encoder")
        expr="+".join(f"between(n,{a},{b-1})" for a,b in c["active"]) or "0"
        # A neutral geometric head rectangle and a red mouth bar; no actual face.
        vf=f"drawbox=x=300:y=420:w=480:h=800:color=0xD8C5A0:t=fill,drawbox=x=420:y=900:w=240:h=24:color=red:t=fill,drawbox=x=420:y=900:w=240:h=120:color=red:t=fill:enable='{expr}',format=yuv420p"
        return [ff,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_threads","1","-f","lavfi","-i","color=c=0x203040:s=1080x1920:r=25","-i",str(wav),"-vf",vf,"-map","0:v:0","-map","1:a:0","-frames:v",str(c["frames"]),"-t",str(c["frames"]/25),"-c:v",enc,"-pix_fmt","yuv420p" if enc=="libx264" else "nv12","-b:v","4M","-threads","4","-c:a","aac","-ar","24000","-ac","1","-b:a","96k",str(out)]
def select(name):
    p.check(name=="tone-mouth-mock-v1","real adapters prohibited");return MockAdapter()
