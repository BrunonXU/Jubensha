"""Bounded local previews, immutable audited versions and a content-aware frame cache."""
import argparse, hashlib, json, os, sys, time, shutil, struct, zlib, datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from machine import ROOT, exclusive, inventory, run_worker, MB

STATE=ROOT/'studio'
REPORTS=STATE/'reports'
HISTORY=STATE/'versions'
CACHE=STATE/'renders'
LOCK=STATE/'.worker.lock'
WORKER=HERE/'blender_job.py'
CFG=json.loads((HERE/'budget.json').read_text('utf-8'))
CATALOG=STATE/'catalog.json'

def checkout_catalog(root=ROOT):
    """Keep full workstation checks strict. A clean source checkout has no private inputs."""
    spec=json.loads((root/'studio/catalog.json').read_text(encoding='utf-8'))
    if any((root/p).exists() for p in ('film/rain.blend','film/rain-silent.mp4',
                                      'studio/sound/cue.js','story.html')):
        return spec
    if not (root/'film/rain.portable.blend').is_file():
        return spec
    spec['default_scene']='film/rain.portable.blend'
    modules=spec['modules']
    for key in list(modules):
        if modules[key].get('scope')=='private' or key=='rain_edit':
            del modules[key]
    modules['editable_scene']['files']=[spec['default_scene']]
    modules['picture_master']['files']=['film/rain-preview.mp4','film-study/night/hall-preview.mp4']
    modules['desktop']['uses']=['illustrations','picture_master','sound']
    return spec

BASE=ROOT/checkout_catalog()['default_scene']

def stamp():return datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
def read(path):return json.loads(path.read_text('utf-8'))
def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
    temp.replace(path)

def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def sha(data):return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
def rel(path):return Path(path).resolve().relative_to(ROOT).as_posix()

def check_assets(spec,previous=None):
    """Fingerprint modules once. A picture master is independent of its later sound edits."""
    previous=previous or {}
    result={};active=set();files={}
    def visit(name):
        if name in active:raise ValueError('资产循环引用 '+name)
        if name in result:return result[name]
        if name not in spec:raise ValueError('未登记的模块 '+name)
        active.add(name)
        m=spec[name]
        refs={child:visit(child) for child in m.get('uses',[])}
        for filename in m['files']:
            path=(ROOT/filename).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():raise ValueError('资产不存在或超出项目 '+filename)
            if filename not in files:files[filename]=digest(path)
        result[name]=sha([refs,{f:files[f] for f in m['files']}])
        active.remove(name)
        return result[name]
    for name in spec:visit(name)
    changed=[name for name in result if previous.get(name)!=result[name]]
    return dict(modules=result,files=files,affected=changed)

def update_assets():
    previous=REPORTS/'assets.json'
    prior=read(previous).get('modules',{}) if previous.is_file() else {}
    indexed=check_assets(checkout_catalog()['modules'],prior)
    write(previous,indexed)
    if indexed['affected']:print('变动涉及',', '.join(indexed['affected']))
    return indexed['affected']

def parse_frames(spec):
    result=set()
    for part in spec.split(','):
        x,_,y=part.partition('-')
        a=int(x);b=int(y) if _ else a
        if a<1 or b<a or b>1048574 or b-a>100000:raise ValueError('帧范围无效')
        result.update(range(a,b+1))
    if not result or len(result)>100000:raise ValueError('帧数无效')
    return sorted(result)

def valid_png(file):
    if not file.is_file() or file.stat().st_size>16*MB:return False
    with file.open('rb') as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        first=True;pixels=False
        while True:
            header=f.read(8)
            if len(header)!=8:return False
            size,kind=struct.unpack('>I4s',header)
            if size>16*MB:return False
            data=f.read(size)
            if len(data)!=size or f.read(4)!=struct.pack('>I',zlib.crc32(kind+data)):return False
            if first and (kind!=b'IHDR' or data[:8]!=struct.pack('>II',480,270)):return False
            first=False
            if kind==b'IDAT' and size:pixels=True
            if kind==b'IEND':return pixels and size==0 and not f.read(1)

def budget_faces(audit):
    """Include render-only subdivision and fixed arrays in the per-object projection."""
    total=audit['summary'].get('evaluated_instance_faces',0)
    stacks={}
    for mod in audit.get('modifiers',[]):
        stacks.setdefault(mod['object'],[]).append(mod)
    for geom in audit.get('geometry',[]):
        if geom['hide_render']:continue
        expanded=geom['original_faces']
        for mod in stacks.get(geom['object'],[]):
            if mod['type'] in ('SUBSURF','MULTIRES'):
                expanded*=4**mod['render_levels']
            elif mod['type']=='ARRAY' and mod['fit']=='FIXED_COUNT':
                expanded*=max(1,mod['count'])
        total+=max(geom['evaluated_faces'],expanded)
    return max(total,audit['summary'].get('faces_with_instances',0))

def estimate(size,summary,n=1,previous=None):
    # Lower bound for previews, revised with observed peaks for subsequent jobs.
    mesh=summary.get('faces_with_instances',summary.get('evaluated_faces',0))*224/MB
    textures=summary.get('texture_bytes_estimate',0)/MB*1.34
    prev=previous or {}
    return dict(ram_mib=round(max(1536+size/MB*6+mesh*2+textures,prev.get('peak_rss_mib',0)*1.4)),
        vram_mib=round(max(1250+mesh+textures,prev.get('peak_vram_delta_mib',0)*1.35)),
        disk_mib=round(128+size/MB*2+max(1,n)*2),frames=n)

def gate(hw,plan,device):
    blocked=[]
    if plan['ram_mib']>min(CFG['max_task_ram_mib'],hw['ram_free_mib']-CFG['reserve_ram_mib']):blocked.append('内存预算不足')
    if hw['workspace']['free_mib']-plan['disk_mib']<CFG['reserve_disk_mib']:blocked.append('工作盘余量不足')
    if hw['system_disk']['free_mib']<CFG['reserve_system_mib']:blocked.append('系统盘余量不足')
    card=hw['gpu']
    if device!='CPU':
        if not card or plan['vram_mib']>min(CFG['max_task_vram_mib'],card['free_mib']-CFG['reserve_vram_mib']):blocked.append('显存预算不足')
        if card.get('load_pct',0)>85:blocked.append('GPU 正忙')
    return blocked

def metrics(report):
    result=dict(report.get('audit',{}).get('summary',{}))
    result.update(report.get('timings',{}))
    result.update(report.get('monitor',{}))
    # Device memory is shared with desktop apps. Host-only audits do not allocate GPU frames.
    if report.get('device')=='CPU':result.pop('peak_vram_delta_mib',None)
    result['blend_bytes']=report.get('blend_bytes',0)
    return result

def compare(now,prev):
    changes={};alerts=[]
    for key,limit in CFG['warning_limits'].items():
        if now.get(key,0)>limit:alerts.append(f'{key} 超出小样参考线 {limit}')
    for key,absolute in CFG['growth'].items():
        if key not in now or key not in prev:continue
        delta=round(now[key]-prev[key],5)
        pct=round(delta/prev[key]*100,2) if prev[key] else None
        changes[key]=dict(before=prev[key],now=now[key],delta=delta,pct=pct)
        if delta>=absolute and (pct is None or pct>=CFG['growth_percent']):
            alerts.append(f'{key} 从 {prev[key]} 增至 {now[key]}，需核对场景与画面对比')
    return changes,alerts

def job(kind,source=None,frame=1,device='CPU',image=None,blend=None,plan=None):
    run=stamp()+'-'+kind
    report=REPORTS/(run+'.json')
    log=report.with_suffix('.log')
    REPORTS.mkdir(exist_ok=True,parents=True)
    hw=inventory()
    size=source.stat().st_size if source else 0
    plan=plan or estimate(size,{})
    failed=gate(hw,plan,device)
    if failed:
        write(report,dict(ok=False,job=kind,errors=failed,hardware=hw,estimate=plan))
        raise RuntimeError('，'.join(failed)+' '+rel(report))
    args=[sys.executable,'-X','utf8','-B',str(WORKER),'--job',kind,'--report',str(report),'--device',device,'--frame',str(frame)]
    for option,value in [('source',source),('image',image),('blend',blend)]:
        if value:args.extend(['--'+option,str(value)])
    use_time=CFG['preview_timeout_s' if image else 'max_audit_s']
    monitor=run_worker(args,log,CFG,use_time)
    result=read(report) if report.exists() else dict(ok=False,job=kind,errors=[dict(message=monitor['stop_reason'] or '进程异常退出，见日志')])
    result.update(hardware=hw,monitor=monitor,estimate=plan,report=rel(report),log=rel(log),blend_bytes=blend.stat().st_size if blend and blend.exists() else size)
    if monitor['returncode'] or monitor['stop_reason']:result['ok']=False
    if image and result['ok'] and not valid_png(image):
        result['ok']=False;result['errors'].append(dict(message='未生成完整的 480×270 PNG'))
    tag=sha([kind,str(source),frame if image else None,device])[:18]
    last=REPORTS/('last-'+tag+'.json')
    before=read(last) if last.exists() else {}
    result['previous_report']=before.get('report')
    now=metrics(result)
    result['diff'],result['growth_alerts']=compare(now,before.get('metrics',{}))
    write(report,result)
    if not result['ok']:
        raise RuntimeError(f"{kind} 已拦截 {result['errors']}，详见 {rel(report)}")
    write(last,dict(report=rel(report),metrics=now))
    print(kind,device,rel(report),result.get('timings'),monitor,flush=True)
    for msg in result['growth_alerts']:print('注意',msg)
    for item in result.get('warnings',[]):print('复查',item['code'],item['message'])
    return result

def doctor():
    probe=job('probe')
    write(REPORTS/'environment.json',probe)
    print(probe['hardware'],probe['devices'])
    return probe

def sample(device):
    folder=STATE/'tests'/stamp()
    result=job('sample',device=device,blend=folder/'test.blend',image=folder/'test.png')
    write(REPORTS/'sample.json',result)
    return result

def catalog(source,report):
    """Only static scene dependencies affect render keys. Web UI, sound and post are independent."""
    records={}
    for item in report['dependencies']:
        p=Path(item['path'])
        if not p.is_file():continue
        records[str(p)]=digest(p)
    records.setdefault(str(source),digest(source))
    key=sha([records,digest(WORKER),report['blender_build']])
    return key,records

def preserve(source,report,records):
    """One object per content hash. History records track logical paths and external links."""
    manifest={}
    for name,h in records.items():
        f=Path(name)
        if not f.is_relative_to(ROOT) or f!=source and f.stat().st_size>128*MB:continue
        if f!=source and f.suffix.lower() not in {'.blend','.png','.jpg','.jpeg','.exr','.hdr','.tif','.webp'}:continue
        target=HISTORY/'objects'/h
        if not target.exists():
            if disk_room(f.stat().st_size/MB)<0:raise RuntimeError('剩余磁盘不足以安全保存版本')
            target.parent.mkdir(parents=True,exist_ok=True)
            tmp=target.with_suffix('.tmp')
            shutil.copyfile(f,tmp)
            if digest(tmp)!=h:raise RuntimeError('归档中资源发生变化，请重新检查')
            tmp.replace(target)
        manifest[rel(f)]=h
    version=sha([records,report['blender_build']])[:20]
    entry=HISTORY/(version+'.json')
    if not entry.exists():
        write(entry,dict(version=version,scene=rel(source),created=stamp(),files=manifest,
                         references=records,report=report['report']))
    return version

def disk_room(needed):
    return shutil.disk_usage(ROOT).free/MB-CFG['reserve_disk_mib']-needed

def restore(version):
    if len(version)!=20 or any(c not in '0123456789abcdef' for c in version):raise ValueError('版本号无效')
    data=read(HISTORY/(version+'.json'))
    folder=STATE/'restored'/(version+'-'+stamp())
    if disk_room(sum((HISTORY/'objects'/h).stat().st_size for h in data['files'].values())/MB)<0:raise RuntimeError('回退空间不足')
    for name,h in data['files'].items():
        p=HISTORY/'objects'/h
        dest=(folder/name).resolve()
        if not dest.is_relative_to(folder) or not p.resolve().is_relative_to(HISTORY/'objects') or digest(p)!=h:
            raise RuntimeError('快照校验未通过')
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
    restored=folder/data['scene']
    print('新副本',restored)
    return job('inspect',restored)

def valid_record(folder,record):
    if not record:return False
    p=folder/record['name']
    return valid_png(p) and digest(p)==record['sha256']

def frame_plan(frames,folder,ledger,reuse=True):
    return [n for n in frames if not reuse or not valid_record(folder,ledger.get(str(n)))]

def enforce_limit(frames):
    if len(frames)>min(3,CFG['max_preview_frames']):
        raise ValueError('每次仅允许 1–3 张小样。长序列可用 plan 核算，未经确认不会开跑。')

def run_scene(source,action,frames,device,force=False):
    if not source.is_file() or source.suffix.lower()!='.blend' or not source.is_relative_to(ROOT):
        raise ValueError('仅接受本项目内的 .blend 文件')
    if action=='preview':enforce_limit(frames)
    affected=update_assets() if action=='check' else []
    before=digest(source)
    inspection=job('inspect',source)
    data=inspection['audit']
    token,records=catalog(source,inspection)
    if records[str(source)]!=before:raise RuntimeError('检查期间源工程发生变化，请重试')
    version=preserve(source,inspection,records)
    if action=='check':frames=[]
    elif data['frame_start']>frames[0] or data['frame_end']<frames[-1]:
        raise ValueError(f"超出工程帧范围 {data['frame_start']}–{data['frame_end']}")
    folder=CACHE/source.stem/(token[:20]+'-'+device)
    index=folder/'frames.json'
    ledger=read(index) if index.exists() else {}
    missing=frame_plan(frames,folder,ledger,data['cache_reusable'] and not force)
    observed=[r.get('metrics',{}) for r in ledger.values()]
    peaks={k:max((m.get(k,0) for m in observed),default=0) for k in ['peak_rss_mib','peak_vram_delta_mib','render_s']}
    projected=budget_faces(data)
    plan=estimate(source.stat().st_size,dict(data['summary'],faces_with_instances=projected),len(missing),peaks)
    plan['projected_faces']=projected
    plan['estimated_render_s']=round(peaks['render_s']*len(missing),2) if observed else None
    reasons=gate(inventory(),plan,device) if missing else []
    if data['summary']['uncached_simulations']:reasons.append('模拟尚未确认缓存状态，先检查或烘焙局部测试')
    info=dict(action=action,source=rel(source),version=version,device=device,inspect_report=inspection['report'],
              frames=frames,cache=rel(folder),scheduled=missing.copy(),estimate=plan,blocked=reasons,
              rendered=[],remaining=missing.copy(),summary=data['summary'],warnings=inspection['warnings'],
              changes=inspection['diff'],growth_alerts=inspection['growth_alerts'],affected_modules=affected)
    status=REPORTS/(stamp()+'-'+action+'.json')
    def publish():
        write(status,info)
        write(REPORTS/('current-'+action+'.json'),info)
    publish()
    print('快照',version,'检查结果',rel(status),'待算帧数',len(missing),'预估',plan,'限制',reasons)
    if action!='preview':return info
    if reasons:raise RuntimeError(' / '.join(reasons))
    if len(missing)>1 and (not observed or inspection['growth_alerts']):
        raise RuntimeError('请先对当前版本及设备出一张小样，再进行多帧抽检。')
    for n in missing:
        img=folder/(f'f{n:06d}-'+stamp()+'.png')
        result=job('render',source,n,device,img,plan=plan)
        if catalog(source,result)[0]!=token:raise RuntimeError('渲染过程中依赖发生变化。该图不进入缓存。')
        ledger[str(n)]=dict(name=img.name,sha256=digest(img),report=result['report'],metrics=metrics(result))
        write(index,ledger)
        info['rendered'].append(n)
        info['remaining'].remove(n)
        publish()
        print('小样',rel(img))
    if not missing:print('已验证缓存完整，不重复渲染')
    return info

def inputs(source):
    files={source,WORKER,HERE/'budget.json',CATALOG}
    for root in [STATE/'library',STATE/'materials',STATE/'animation',STATE/'lighting',STATE/'cameras',STATE/'post',ROOT/'film']:
        files.update(p for p in root.rglob('*') if p.suffix.lower() in {'.blend','.py','.exr','.hdr','.jpg','.png','.json'})
    last=REPORTS/'current-check.json'
    if last.exists():
        record=read(last)
        if record['source']==rel(source):
            files.update(Path(d['path']) for d in read(ROOT/record['inspect_report'])['dependencies'])
    return [(str(p),p.stat().st_mtime_ns if p.exists() else -1) for p in sorted(files)]

def watch(source,device):
    previous=None
    while True:
        sig=inputs(source)
        if previous!=sig:
            time.sleep(1.5)
            if inputs(source)!=sig:continue
            try:
                with exclusive(LOCK):run_scene(source,'check',[],device)
            except (OSError,ValueError,RuntimeError) as exc:
                print('检查未通过',exc,flush=True)
                if '占用制作锁' in str(exc):
                    time.sleep(2.5)
                    continue
            previous=inputs(source)
        time.sleep(2.5)

def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('action',nargs='?',default='check',choices=['doctor','sample','check','preview','plan','watch','restore','test'])
    ap.add_argument('--scene',default=str(BASE))
    ap.add_argument('--version',default='')
    ap.add_argument('--device',choices=['CPU','OPTIX','CUDA'],default='OPTIX')
    ap.add_argument('--frames',default='118',help='例如 118 或 1,97,193，帧段 1-384 仅用于规划')
    ap.add_argument('--force',action='store_true',help='只重算指定的小样帧，不删除旧帧')
    args=ap.parse_args()
    source=Path(args.scene).resolve()
    if args.action=='watch':return watch(source,args.device)
    with exclusive(LOCK):
        if args.action=='doctor':doctor()
        elif args.action=='sample':sample(args.device)
        elif args.action=='restore':restore(args.version)
        elif args.action=='test':
            import unittest
            tests=unittest.defaultTestLoader.discover(str(HERE),'test_*.py')
            if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():sys.exit(1)
        else:run_scene(source,args.action,parse_frames(args.frames),args.device,args.force)

if __name__=='__main__':
    try:main()
    except (ValueError,RuntimeError,OSError) as exc:
        print('未继续执行：',exc,file=sys.stderr)
        sys.exit(1)
