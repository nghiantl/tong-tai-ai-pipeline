"""Read-only hardware inventory. No encoding, downloads or renderer invocation."""
import argparse,json,platform,shutil,subprocess,os
from pathlib import Path
GIB=1024**3
def command(args):
    try:
        r=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=20,check=False)
        return {"ok":r.returncode==0,"output":r.stdout,"error":r.stderr,"returncode":r.returncode}
    except (OSError,subprocess.TimeoutExpired) as e:return {"ok":False,"error":str(e),"output":""}
def tool(name,runner=command):
    path=shutil.which(name)
    if not path:return {"available":False,"path":None,"version":None,"encoders":[]}
    version=runner([path,"-version"])
    result={"available":version["ok"],"path":path,"version":version["output"].splitlines()[0] if version["output"] else None,"encoders":[]}
    if name=="ffmpeg" and version["ok"]:
        listing=runner([path,"-hide_banner","-encoders"])
        result["encoder_probe_ok"]=listing["ok"]
        result["encoders"]=[line.split()[1] for line in listing["output"].splitlines() if len(line.split())>=2 and len(line.split()[0])==6 and line.split()[0][0] in "VAS" and line.split()[1]!="="]
    return result
def disk(path):
    try:
        u=shutil.disk_usage(path);return {"path":str(path),"free_bytes":u.free,"total_bytes":u.total,"available":True}
    except OSError:return {"path":str(path),"available":False,"free_bytes":None}
def gates(system,production,ffmpeg,ffprobe):
    findings=[]
    for name,d,minimum in (("system",system,15),("production",production,30)):
        if not d["available"] or d["free_bytes"]<minimum*GIB:findings.append({"code":name+"_disk_low_or_unknown","severity":"blocker","planning_minimum_gib":minimum})
    if not ffmpeg["available"] or not ffprobe["available"]:findings.append({"code":"ffmpeg_or_ffprobe_unavailable","severity":"blocker"})
    if "libx264" not in ffmpeg["encoders"]:findings.append({"code":"cpu_h264_encoder_unconfirmed","severity":"blocker"})
    return findings
def inventory(output):
    windows=platform.system()=="Windows"
    cpu={"name":platform.processor(),"logical":os.cpu_count(),"physical":None};ram=None;gpu=[];probe_errors=[]
    if windows:
        script="$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $p=Get-CimInstance Win32_Processor; $m=Get-CimInstance Win32_ComputerSystem; $g=Get-CimInstance Win32_VideoController; @{cpu=@($p|Select-Object Name,NumberOfCores,NumberOfLogicalProcessors);ram=$m.TotalPhysicalMemory;gpu=@($g|Select-Object Name,AdapterRAM,DriverVersion)}|ConvertTo-Json -Depth 4 -Compress"
        result=command(["powershell.exe","-NoProfile","-NonInteractive","-Command",script])
        try:
            if not result["ok"]:raise ValueError(result["error"])
            d=json.loads(result["output"]);cpu=d["cpu"];ram=d["ram"];gpu=d["gpu"]
        except (ValueError,KeyError) as e:probe_errors.append(str(e))
    else:
        try:ram=os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")
        except (ValueError,OSError,AttributeError):pass
        probe_errors.append("GPU and physical CPU inventory not probed on non-Windows")
    system=disk(Path(os.environ.get("SystemDrive","C:")+"/") if windows else Path("/"))
    production=disk(output)
    ffmpeg=tool("ffmpeg");ffprobe=tool("ffprobe")
    findings=gates(system,production,ffmpeg,ffprobe)
    return {"mode":"local_inventory","os":platform.platform(),"cpu":cpu,"ram_bytes":ram,"gpu":gpu,"probe_errors":probe_errors,"system_disk":system,"production_disk":production,"ffmpeg":ffmpeg,"ffprobe":ffprobe,"findings":findings,"render_authorized":False,"qualification":"inventory_only; encoder listing does not prove runtime support; thresholds are planning policy"}
