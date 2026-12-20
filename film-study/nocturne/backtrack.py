"""Use the existing 3D swing and the same view transforms for two additional viewpoints.
Run the camera path back out through the door but keep the pendulum, rain and elapsed time moving forwards."""
from pathlib import Path
import numpy as np, json,sys,shutil
P=Path(__file__).resolve().parent;A=P.parent;root=A.parent
sys.path.insert(0,str(A))
import yard_preview as play
from machine import inventory,exclusive
keys=json.loads(play.read('work/yard_keys.json'));out=[]
for f in range(384):
    if f<168:
        a=f/167.
        # Move closer to the tree without changing the focal length.
        vp,_,co,focus=keys[200+f]
        rig=np.array(vp)
        new=np.array(co)+np.array([.08+.536*a,.39+1.15*a,-.19+.08*a])
        rig[:,3]+=rig[:,:3]@(np.array(co)-new)
        vp=rig.tolist();co=new.tolist();focus=4.47-1.18*a
    else:
        u=min(1.,(f-168)/129.)
        vp,_,co,focus=keys[round(240-154*(u*.64+u*u*(3.-2.*u)*.36))]
    out.append([vp,keys[f][1],co,focus])
for name in ['garden.npy','swing.npy','near.npy']:
    if not (P/name).exists():shutil.copyfile(A/'work'/name,P/name)
play.work=P
read=play.read
play.read=lambda rel:json.dumps(out) if rel=='work/yard_keys.json' else read(rel)
if __name__=='__main__':
    with exclusive(root/'studio/.worker.lock'):
        h=inventory();assert h['ram_free_mib']>10600 and h['gpu']['free_mib']>3010 and h['workspace']['free_mib']>21000
        play.preview(False)
