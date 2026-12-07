"""Only assemble owner-approved takes, exact locked 180s; Python 3 + ffmpeg/ffprobe."""
import csv,json,subprocess,tempfile,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'production-plan.json').read_text(encoding='utf-8'))
rows=list(csv.DictReader((ROOT/'edit-list.csv').open(encoding='utf-8-sig',newline='')))
shots=plan['shots']
if [r['shot'] for r in rows]!=[s['id'] for s in shots]:
    sys.exit('Edit list missing shots or out of order')
errors=[]
for s,r in zip(shots,rows):
    p=ROOT/r['file']
    if r['owner_qa']!='PASS': errors.append(s['id']+': owner_qa not PASS')
    if not p.is_file(): errors.append(s['id']+': missing '+r['file']); continue
    try:
        t=float(r['trim_in']); gain=float(r['gain_db'])
        if not math.isfinite(t) or t<0 or not math.isfinite(gain): raise ValueError()
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
        if not any(x['codec_type']=='video' for x in probe['streams']) or not any(x['codec_type']=='audio' for x in probe['streams']): raise ValueError()
        if float(probe['format']['duration']) + .025 < t+s['duration']: raise ValueError()
    except Exception: errors.append(s['id']+': invalid source/trim/audio')
if errors: sys.exit('BLOCKED:\n'+'\n'.join(errors))
with tempfile.TemporaryDirectory(prefix='ep01-edit-') as d:
    d=Path(d)
    for i,(s,r) in enumerate(zip(shots,rows)):
        p=ROOT/r['file']; t=float(r['trim_in']); length=s['duration']; gain=float(r['gain_db'])
        frames=round(length*24)
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',str(p),'-t',str(length),'-vf','scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24','-af',f'volume={gain}dB,alimiter=limit=0.95:level=false,afade=t=in:d=0.04,afade=t=out:st={length-0.04}:d=0.04','-frames:v',str(frames),'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-ac','2','-b:a','192k',str(d/f'{i:02}.mp4')],check=True)
    (d/'list.txt').write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(len(shots))))
    # Re-encode continuous timestamps; clip output to locked 180s.
    out=ROOT/'EP01-Final.mp4'
    if out.exists(): sys.exit('Output exists; rename it before another render.')
    subprocess.run(['ffmpeg','-v','error','-n','-f','concat','-safe','0','-i',str(d/'list.txt'),'-t','180','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)],check=True)
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(out)]))
    if abs(duration-180)>.1: sys.exit(f'Duration QA failed: {duration}')
    print(out,duration)
