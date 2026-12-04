"""Windows job-object guard. The runtime starts only after its wrapper is assigned."""
import ctypes, os, platform, shutil, subprocess, sys, time, json
from pathlib import Path, PureWindowsPath
import prepare as p

def normalize_windows_env(source):
    """Case-insensitive Windows variables remain consistent in a plain dict."""
    env={}
    for key,value in source.items():
        k=key.upper()
        p.require(k not in env or env[k]==value,"conflicting Windows environment variable: "+k)
        env[k]=value
    root=env.get("SYSTEMROOT")
    drive=env.get("SYSTEMDRIVE")
    p.require(isinstance(root,str) and root and PureWindowsPath(root).is_absolute(),"missing or invalid SYSTEMROOT")
    p.require(isinstance(drive,str) and len(drive)==2 and drive[0].isascii() and drive[0].isalpha() and drive[1]==":" and PureWindowsPath(root).drive.upper()==drive.upper(),"missing or invalid SYSTEMDRIVE")
    return env

def offline_env(runtime,source=None,temp=None):
    env=normalize_windows_env(os.environ if source is None else source)
    system32=Path(env["SYSTEMROOT"])/"System32"
    p.require(system32.is_dir(),"Windows System32 directory missing")
    env["PATH"]=str(runtime)+os.pathsep+str(system32)
    env["HF_HUB_OFFLINE"]="1";env["TRANSFORMERS_OFFLINE"]="1"
    if temp is not None:
        p.require(temp.is_dir(),"existing D temp required")
        env["TEMP"]=env["TMP"]=str(temp)
    for key in list(env):
        if key.endswith("_PROXY"):env.pop(key)
    return env

# The wrapper cannot launch the child before it receives the release signal.
WRAPPER="import sys,subprocess,json; a=json.loads(sys.stdin.buffer.readline()); sys.exit(subprocess.call(a,stdin=subprocess.DEVNULL,shell=False))"
class WindowsJob:
    def __init__(self,limit):
        p.require(platform.system()=="Windows","Windows job objects required")
        from ctypes import wintypes as w
        size=ctypes.c_size_t; u64=ctypes.c_ulonglong
        class Basic(ctypes.Structure):
            _fields_=[("PerProcessUserTimeLimit",ctypes.c_longlong),("PerJobUserTimeLimit",ctypes.c_longlong),("LimitFlags",w.DWORD),("MinimumWorkingSetSize",size),("MaximumWorkingSetSize",size),("ActiveProcessLimit",w.DWORD),("Affinity",size),("PriorityClass",w.DWORD),("SchedulingClass",w.DWORD)]
        class Io(ctypes.Structure):
            _fields_=[(n,u64) for n in ("ReadOperationCount","WriteOperationCount","OtherOperationCount","ReadTransferCount","WriteTransferCount","OtherTransferCount")]
        class Extended(ctypes.Structure):
            _fields_=[("BasicLimitInformation",Basic),("IoInfo",Io),("ProcessMemoryLimit",size),("JobMemoryLimit",size),("PeakProcessMemoryUsed",size),("PeakJobMemoryUsed",size)]
        class Accounting(ctypes.Structure):
            _fields_=[("TotalUserTime",ctypes.c_longlong),("TotalKernelTime",ctypes.c_longlong),("ThisPeriodTotalUserTime",ctypes.c_longlong),("ThisPeriodTotalKernelTime",ctypes.c_longlong),("TotalPageFaultCount",w.DWORD),("TotalProcesses",w.DWORD),("ActiveProcesses",w.DWORD),("TotalTerminatedProcesses",w.DWORD)]
        self.Extended=Extended;self.Accounting=Accounting;self.k=ctypes.WinDLL("kernel32",use_last_error=True)
        k=self.k
        for name,args,res in [("CreateJobObjectW",[ctypes.c_void_p,w.LPCWSTR],w.HANDLE),("SetInformationJobObject",[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD],w.BOOL),("AssignProcessToJobObject",[w.HANDLE,w.HANDLE],w.BOOL),("QueryInformationJobObject",[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD)],w.BOOL),("TerminateJobObject",[w.HANDLE,w.UINT],w.BOOL),("CloseHandle",[w.HANDLE],w.BOOL)]:
            fn=getattr(k,name);fn.argtypes=args;fn.restype=res
        self.handle=k.CreateJobObjectW(None,None)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        info=Extended();info.BasicLimitInformation.LimitFlags=0x200|0x2000;info.JobMemoryLimit=limit
        if not k.SetInformationJobObject(self.handle,9,ctypes.byref(info),ctypes.sizeof(info)):
            self.close();raise ctypes.WinError(ctypes.get_last_error())
    def assign(self,process):
        if not self.k.AssignProcessToJobObject(self.handle,int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())
    def query(self):
        ext=self.Extended();acc=self.Accounting()
        for n,obj in ((9,ext),(1,acc)):
            if not self.k.QueryInformationJobObject(self.handle,n,ctypes.byref(obj),ctypes.sizeof(obj),None):
                raise ctypes.WinError(ctypes.get_last_error())
        return {"peak_job_memory_bytes":int(ext.PeakJobMemoryUsed),"cpu_seconds":(acc.TotalUserTime+acc.TotalKernelTime)/1e7,"active_processes":int(acc.ActiveProcesses)}
    def terminate(self):
        if self.handle and not self.k.TerminateJobObject(self.handle,1):raise ctypes.WinError(ctypes.get_last_error())
    def close(self):
        if self.handle:self.k.CloseHandle(self.handle);self.handle=None

def guarded_run(argv,cwd,env,log,timeout,ram_ceiling,system_root,output_root,system_reserve,output_reserve):
    p.require(platform.system()=="Windows" and type(argv) is list and argv and all(isinstance(x,str) for x in argv),"Windows explicit argv required")
    p.require(1<=timeout<=1800 and 0<ram_ceiling<=24*p.GIB,"resource cap")
    p.require(not log.exists() and cwd.is_dir(),"new log and existing cwd")
    system_min=shutil.disk_usage(system_root).free; output_min=shutil.disk_usage(output_root).free
    p.require(system_min>=system_reserve and output_min>=output_reserve,"initial disk reserve")
    job=WindowsJob(ram_ceiling);proc=None;started=time.monotonic();timed_out=False;trigger=False
    try:
        with log.open("xb") as sink:
            proc=subprocess.Popen([sys.executable,"-I","-S","-c",WRAPPER],cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=sink,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW)
            try:job.assign(proc)
            except Exception:
                proc.kill();proc.wait();raise
            proc.stdin.write(json.dumps(argv,ensure_ascii=True).encode("ascii")+b"\n");proc.stdin.close()
            while proc.poll() is None:
                elapsed=time.monotonic()-started
                system_min=min(system_min,shutil.disk_usage(system_root).free)
                output_min=min(output_min,shutil.disk_usage(output_root).free)
                timed_out=elapsed>=timeout
                trigger=system_min<system_reserve or output_min<output_reserve or log.stat().st_size>16*1024**2
                if timed_out or trigger:
                    job.terminate();break
                time.sleep(0.2)
            proc.wait(timeout=10)
            stats=job.query()
            # No descendant may remain after the wrapper exited.
            if stats["active_processes"]:
                job.terminate();trigger=True
            system_min=min(system_min,shutil.disk_usage(system_root).free)
            output_min=min(output_min,shutil.disk_usage(output_root).free)
            elapsed=time.monotonic()-started
            trigger=trigger or system_min<system_reserve or output_min<output_reserve or log.stat().st_size>16*1024**2 or stats["peak_job_memory_bytes"]>ram_ceiling
            return {**stats,"elapsed_seconds":elapsed,"exit_code":proc.returncode,"timed_out":timed_out,"resource_guard_triggered":trigger,"min_system_free_bytes":system_min,"min_output_free_bytes":output_min,"resource_guard":"windows_job_memory_limit_and_kill_on_close","memory_limit_bytes":ram_ceiling}
    finally:
        job.close()
        if proc is not None and proc.poll() is None:
            proc.kill();proc.wait()
