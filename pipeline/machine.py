"""Windows worker measurements. VRAM observations are device-wide, not per process."""
import ctypes as c
import os, shutil, platform, winreg, time, subprocess
from pathlib import Path
from contextlib import contextmanager
import msvcrt

MB=1024**2
ROOT=Path(__file__).resolve().parent.parent
SYSTEM=Path(os.environ.get("SystemDrive","C:")+"/")
kernel=c.WinDLL("kernel32", use_last_error=True)
memory_info=c.WinDLL("psapi").GetProcessMemoryInfo
memory_info.argtypes=[c.c_void_p,c.c_void_p,c.c_uint32]

def memory():
    fields=(c.c_uint64*8)()
    c.c_uint32.from_buffer(fields).value=c.sizeof(fields)
    if not kernel.GlobalMemoryStatusEx(c.byref(fields)):
        raise c.WinError(c.get_last_error())
    return fields[1]//MB,fields[2]//MB

def disk(folder):
    size=shutil.disk_usage(folder)
    return {"path":str(Path(folder).anchor),"total_mib":size.total//MB,"free_mib":size.free//MB}

def physical_cores():
    size=c.c_ulong()
    fn=kernel.GetLogicalProcessorInformationEx
    fn(0,None,c.byref(size))
    buf=c.create_string_buffer(size.value)
    if not fn(0,buf,c.byref(size)):return None
    count=pos=0
    while pos<size.value:
        step=c.c_uint32.from_buffer(buf,pos+4).value
        if step<8:break
        count+=1
        pos+=step
    return count

class GPUMeter:
    def __init__(self):
        self.handle=c.c_void_p()
        self.n=None
        try:
            nv=c.CDLL("nvml.dll")
            if nv.nvmlInit_v2() or nv.nvmlDeviceGetHandleByIndex_v2(0,c.byref(self.handle)):return
            self.n=nv
        except (AttributeError,OSError):
            pass
    def query(self):
        if not self.n:return {}
        fields=(c.c_uint64*3)()
        if self.n.nvmlDeviceGetMemoryInfo(self.handle,c.byref(fields)):return {}
        util=(c.c_uint*2)()
        state=dict(total_mib=fields[0]//MB,free_mib=fields[1]//MB,used_mib=fields[2]//MB)
        if not self.n.nvmlDeviceGetUtilizationRates(self.handle,c.byref(util)):state["load_pct"]=util[0]
        return state
    def describe(self):
        data=self.query()
        if data:
            name=c.create_string_buffer(160)
            driver=c.create_string_buffer(90)
            self.n.nvmlDeviceGetName(self.handle,name,len(name))
            self.n.nvmlSystemGetDriverVersion(driver,len(driver))
            data.update(name=name.value.decode(errors='replace'),driver=driver.value.decode())
        return data

gpu=GPUMeter()
def inventory():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
        chip=winreg.QueryValueEx(key,'ProcessorNameString')[0]
    total,free=memory()
    paths=[base/"Blender Foundation" for base in [Path(os.getenv("ProgramFiles","C:/Program Files")),Path(os.getenv("LOCALAPPDATA","."))/"Programs"]]
    desktop=[str(p) for base in paths for p in base.glob("Blender*/blender.exe")]
    if shutil.which("blender"):desktop.append(shutil.which("blender"))
    return dict(cpu=chip,cores=physical_cores(),logical=os.cpu_count(),system=platform.platform(),
                ram_total_mib=total,ram_free_mib=free,gpu=gpu.describe(),workspace=disk(ROOT),
                system_disk=disk(SYSTEM),blender_desktop=sorted(set(desktop)))

@contextmanager
def exclusive(path):
    path.parent.mkdir(exist_ok=True,parents=True)
    with open(path,"a+b") as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError("已有三维任务占用制作锁，请等待该任务结束。")
        try:yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def rss(process):
    # PROCESS_MEMORY_COUNTERS: 2 DWORD then 8 SIZE_T fields (64-bit Python).
    values=(c.c_size_t*9)()
    if not memory_info(int(process._handle),c.byref(values),c.sizeof(values)):return 0
    return values[1]//MB

def run_worker(args,log,limits,timeout):
    using_gpu=args[args.index('--device')+1]!='CPU'
    before=gpu.query().get('used_mib',0)
    start=time.monotonic()
    peak_ram=peak_gpu=delta=0
    min_ram=memory()[1]
    reason=''
    profile=ROOT/'output'/'bpy-profile'
    profile.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,OMP_NUM_THREADS='6',OPENBLAS_NUM_THREADS='1',PYTHONUTF8='1',
             BLENDER_USER_RESOURCES=str(profile),BLENDER_USER_EXTENSIONS=str(profile/'extensions'))
    with log.open('wb') as file:
        proc=subprocess.Popen(args,stdout=file,stderr=subprocess.STDOUT,env=env,cwd=ROOT,
                              creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        try:
            while True:
                peak_ram=max(peak_ram,rss(proc))
                min_ram=min(min_ram,memory()[1])
                state=gpu.query()
                peak_gpu=max(peak_gpu,state.get('used_mib',0))
                delta=max(delta,peak_gpu-before)
                if proc.poll() is not None:break
                if time.monotonic()-start>timeout:reason="超过预览时限"
                elif peak_ram>limits["max_task_ram_mib"] or min_ram<limits["reserve_ram_mib"]:reason="RAM 触及保护线"
                elif using_gpu and (not state or state['free_mib']<limits['reserve_vram_mib'] or delta>limits['max_task_vram_mib']):reason="GPU 监测失效或可用显存不足"
                elif disk(ROOT)['free_mib']<limits['reserve_disk_mib'] or disk(SYSTEM)['free_mib']<limits['reserve_system_mib']:reason="存储空间触及保护线"
                if reason:break
                time.sleep(.08)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait()
            peak_ram=max(peak_ram,rss(proc))
    return dict(returncode=proc.returncode,stop_reason=reason,peak_rss_mib=peak_ram,
                peak_device_used_mib=peak_gpu,peak_vram_delta_mib=delta,free_ram_min_mib=min_ram,
                elapsed_s=round(time.monotonic()-start,3))
