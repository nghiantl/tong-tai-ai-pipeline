"""Lossless intermediate scene assembly and bounded synthetic track mixing."""
import math,struct,wave
from pathlib import Path
import qualification as h
from qualification import p
def scene_args(ff,scene,selected,target):
    p.require(scene in h.scenes(),"exact scene only")
    group=selected[scene["first_shot"]:scene["end_shot"]]
    args=[ff,"-nostdin","-n","-v","error","-filter_complex_threads","1"]
    for row,path,wav in group:args+=["-i",str(path)]
    n=len(group)
    graph=";".join(f"[{i}:v]setpts=PTS-STARTPTS,setsar=1[v{i}]" for i in range(n))
    graph+=";"+"".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0[v]"
    return args+["-filter_complex",graph,"-map","[v]","-an","-c:v","libx264","-preset","ultrafast","-qp","0","-pix_fmt","yuv420p","-threads","4","-r","25",str(target)]
def final_args(ff,paths,folder):
    p.require(len(paths)==4,"four scenes required")
    args=[ff,"-nostdin","-n","-v","error","-filter_complex_threads","1"]
    for x in paths:args+=["-i",str(x)]
    args+=["-i",str(folder/"timeline.wav")]
    graph=";".join(f"[{i}:v]setpts=PTS-STARTPTS,setsar=1[v{i}]" for i in range(4))+";[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]"
    return args+["-filter_complex",graph,"-map","[v]","-map","4:a:0","-c:v","libx264","-pix_fmt","yuv420p","-threads","4","-r","25","-t","30","-c:a","aac","-ar","24000","-ac","1","-b:a","96k",str(folder/"synthetic-30s.mp4")]
def mix_tracks(voice,bed):
    p.require(len(voice)==len(bed) and len(voice)%2==0,"track lengths")
    mixed=bytearray()
    for (a,),(b,) in zip(struct.iter_unpack("<h",voice),struct.iter_unpack("<h",bed)):
        value=a+b
        p.require(abs(value)<=23170,"mix headroom exceeded")
        mixed.extend(struct.pack("<h",value))
    return bytes(mixed)
def bed_pcm():
    # 200 Hz quiet calibration tone only where the 400 Hz fixture is active.
    # No music, no film speech. Integer cycles per 40ms window.
    active={i for r in h.timeline() for a,b in r["active_windows"] for i in range(a,b)}
    one=b"".join(struct.pack("<h",round(600*math.sin(2*math.pi*200*i/24000))) for i in range(960))
    return b"".join(one if i in active else bytes(1920) for i in range(750))
def write_pcm(path,pcm):
    with Path(path).open("xb") as f:
        with wave.open(f,"wb") as w:w.setparams((1,2,24000,0,"NONE","not compressed"));w.writeframes(pcm)
def emoji_status(font_report):
    missing=font_report["missing_production"]
    # U+FE0F is a variation selector, not necessarily a standalone glyph.
    return {"required":"❤️","codepoints":["U+2764","U+FE0F"],"missing_production":missing,"base_heart_covered":"U+2764" not in missing,"variation_sequence_verified":False,"status":"blocked_pending_glyph_and_visual_qualification","render_authorized":False}
