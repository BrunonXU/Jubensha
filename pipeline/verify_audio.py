"""Check a local edit against the two archived cuts and the unmodified picture."""
from pathlib import Path
import argparse, json, subprocess, hashlib, shutil
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SOUND=ROOT/'studio/sound'
FF=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'),shutil.which('ffmpeg'))
RATE=44100
def read(path,*args):
    return subprocess.check_output([str(FF),'-loglevel','error','-nostdin','-i',str(path),*args,'pipe:1'])
def pcm(path):
    return np.frombuffer(read(path,'-map','0:a:0','-ar',str(RATE),'-ac','2','-f','f32le'),'<f4').reshape(-1,2)
def frame_hash(path):
    return read(path,'-map','0:v:0','-c:v','copy','-f','hash').decode('ascii').strip()
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def check(movie):
    a,b=map(pcm,[SOUND/'JVKE-intro-000-003.wav', SOUND/'JVKE-127-140.wav'])
    require((len(a),len(b))==(3*RATE,13*RATE),'Wrong audio cut length')
    hashes=[hashlib.sha256(x.tobytes()).hexdigest() for x in (a,b)]
    source=json.loads((ROOT/'studio/reports/source-check.json').read_text('utf-8'))
    require(hashes==[cut['sha256'] for cut in source['checks']],'Archived WAV differs from source extraction')
    orig=frame_hash(ROOT/'film/rain-silent.mp4')
    require(orig==frame_hash(movie),'Picture differs from master')
    out=pcm(movie)
    require(len(out)==RATE*16 and np.isfinite(out).all(),'Incorrect track length or invalid signal')
    require(0<np.max(np.abs(out))<.98,'Invalid peak or clipping risk')
    ref=np.concatenate([a,b],axis=0)
    checks={}
    for x,y in [(.1,2.93),(3.07,15.52)]:
        window=slice(round(x*RATE),round(y*RATE))
        correlation=np.corrcoef(out[window].flatten(),ref[window].flatten())[0,1]
        require(correlation>.97,'Source alignment check failed')
        checks[str(x)+'-'+str(y)]=float(correlation)
    result=dict(movie=movie.name,rate=RATE,channels=2,duration=len(out)/RATE,video_hash=orig,
                peak_dbfs=float(20*np.log10(np.abs(out).max())),match=checks,
                raw_pcm_sha256=hashes,extraction_record_matches=True)
    peaks=np.max(np.abs(out.reshape(160,-1)),axis=1)
    result['peaks']=np.maximum(2,np.rint(100*np.sqrt(peaks/peaks.max()))).astype(int).tolist()
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--movie',type=Path,default=ROOT/'等雨停-JVKE试剪.mp4')
    parser.add_argument('--write-web-cue',action='store_true')
    args=parser.parse_args()
    data=check(args.movie)
    if args.write_web_cue:
        if args.movie.resolve().parent!=ROOT:raise ValueError('Web cue must refer to a project-root file')
        cue=dict(src=data['movie'],peaks=data['peaks'])
        (SOUND/'cue.js').write_text('window.filmCue = '+json.dumps(cue,ensure_ascii=False)+';\n',encoding='utf-8')
    del data['peaks']
    report=ROOT/'studio/reports/audio.json'
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(report.read_text('utf-8'))
