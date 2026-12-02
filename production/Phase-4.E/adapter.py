"""Deterministic geometric adapter contract, NOT neural I2V."""
from abc import ABC,abstractmethod
import i2v_plan as p
class Adapter(ABC):
    @abstractmethod
    def command(self,ff,config,encoder,output):...
class MockAdapter(Adapter):
    id="geometric-mock-v1"
    neural=False
    def command(self,ff,c,encoder,output):
        p.validate(c);p.check(encoder in ("libx264","h264_qsv","h264_amf"),"encoder")
        # A fixed synthetic color field and colored square. Seed determines initial position.
        n=c["frames"];x=280+c["seed"]%40;y=700
        dx={"right":240,"left":-160,"down":0,"hold":0}[c["direction"]]
        dy=200 if c["direction"]=="down" else 0
        graph=f"[0:v][1:v]overlay=x='{x}+({dx})*(n-1)/{n-1}':y='{y}+({dy})*(n-1)/{n-1}':eval=frame,format=yuv420p[v]"
        return [ff,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_complex_threads","1","-f","lavfi","-i","color=c=0x203040:s=1080x1920:r=25","-f","lavfi","-i","color=c=red:s=240x240:r=25","-filter_complex",graph,"-map","[v]","-frames:v",str(n),"-an","-c:v",encoder,"-pix_fmt","yuv420p" if encoder=="libx264" else "nv12","-b:v","4M","-threads","4",str(output)]
def select(name):
    p.check(name=="geometric-mock-v1","real adapters prohibited")
    return MockAdapter()
