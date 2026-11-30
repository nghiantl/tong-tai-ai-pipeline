"""AQ policy, pure stdlib for PCM inspection; numpy only for float inference output."""
import math, wave, struct
POLICY="aq-v1"
MAX_ATTEMPTS=3
HEADROOM=10**(-3/20)
def metrics(samples,rate=24000):
    if not samples: raise ValueError("Empty audio")
    n=len(samples)
    peak=max(abs(s) for s in samples)
    rms=math.sqrt(sum(s*s for s in samples)/n)
    longest=run=0
    for s in samples:
        run=run+1 if abs(s)<0.001 else 0
        longest=max(longest,run)
    return {"peak":peak,"rms_dbfs":20*math.log10(max(rms,1e-12)),
            "clipped_samples":sum(s>=32767/32768 or s<=-1 for s in samples),
            "longest_quiet_seconds":longest/rate}
def inspect_wav(path):
    with wave.open(str(path),"rb") as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,24000): raise ValueError("Invalid PCM format")
        raw=w.readframes(w.getnframes())
        if len(raw)!=w.getnframes()*2: raise ValueError("Truncated PCM")
    return metrics([v[0]/32768 for v in struct.iter_unpack("<h",raw)])
def flags(m):
    return [name for name,failed in [
        ("clipping",m["clipped_samples"]>0),
        ("headroom",m["peak"]>HEADROOM+1/32768),
        ("rms",not -40<=m["rms_dbfs"]<=-6),
        ("silence",m["longest_quiet_seconds"]>1.5)] if failed]
def prepare_float(audio):
    import numpy as np
    a=np.asarray(audio)
    if a.dtype.kind!="f": raise ValueError("Expected float inference output before quantization")
    a=a.squeeze()
    if a.ndim!=1 or not a.size or not np.isfinite(a).all(): raise ValueError("Invalid float audio")
    peak=float(np.max(np.abs(a)))
    gain=min(1.,HEADROOM/max(peak,1e-12))
    return a*gain,{"raw_peak":peak,"gain":gain}
def write_pcm(path,a):
    import numpy as np
    pcm=np.rint(a*32768).astype("<i2")
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(pcm.tobytes())
def delivery(base,emotion):
    # Prosody proxy only: no native emotion conditioning is claimed.
    factors={"neutral":1.,"warm":.98,"happy":1.03,"sad":.95,"tense":1.02,"firm":1.,"cold":.98,"angry":1.03,"surprised":1.02,"moved":.95}
    if emotion not in factors: raise ValueError("Unknown emotion")
    return round(max(.85,min(1.15,base*factors[emotion])),3)
