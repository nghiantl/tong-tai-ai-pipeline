"""Four distinct fixed FFmpeg mock routes; no film inputs or model calls."""
import engine_plan as p
def command(ff,task,out):
    p.authorize(task)
    n=task["frames"];tech=task["technique"]
    # Deliberately small 320x568 fixtures for orchestration qualification only.
    base=[ff,"-nostdin","-n","-hide_banner","-loglevel","error","-filter_complex_threads","1","-filter_threads","1","-f","lavfi","-i","color=c=0x203040:s=320x568:r=25"]
    tail=["-frames:v",str(n),"-t",str(n/25),"-c:v","libx264","-pix_fmt","yuv420p","-threads","2"]
    if tech=="motion_2_5d":
        base+=["-f","lavfi","-i","color=c=red:s=48x48:r=25","-filter_complex",f"[0:v][1:v]overlay=x='40+120*(n-1)/{n-1}':y=220:eval=frame[v]","-map","[v]","-an"]
    elif tech=="image_to_video":
        base+=["-f","lavfi","-i","color=c=red:s=48x48:r=25","-filter_complex",f"[0:v][1:v]overlay=x=136:y='100+160*(n-1)/{n-1}':eval=frame[v]","-map","[v]","-an"]
    elif tech=="lip_sync":
        base+=["-f","lavfi","-i","aevalsrc=0.18*sin(2*PI*400*t)*between(t\\,0.4\\,1.599999):s=24000","-vf","drawbox=x=88:y=100:w=144:h=300:color=0xD8C5A0:t=fill,drawbox=x=112:y=280:w=96:h=8:color=red:t=fill,drawbox=x=112:y=280:w=96:h=40:color=red:t=fill:enable='between(n,10,39)'","-map","0:v:0","-map","1:a:0","-c:a","aac","-ar","24000","-ac","1"]
    else:
        # Three white bars represent layout geometry, NOT actual text/font rendering.
        base+=["-vf","drawbox=x=60:y=220:w=200:h=12:color=white:t=fill,drawbox=x=80:y=250:w=160:h=12:color=white:t=fill,drawbox=x=100:y=280:w=120:h=12:color=white:t=fill","-an"]
    return base+tail+[str(out)]
