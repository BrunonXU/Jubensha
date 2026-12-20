"""Second edit. Add room air, a door roll, a low glass resonator and quieter gaps to the existing soundtrack."""
import sys,subprocess as sp
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from yard_sound import ff,load,peak,power,air,env,pan,add,gain,R
import numpy as np
rng=np.random.default_rng(263)
y=load(P.parent/'work/film-master.wav',duration=108);n=len(y)
t=np.arange(n)/R
def shape(p):return np.interp(t,*zip(*p))
y*=shape([(0,.92),(7,.9),(15,.78),(18,.86),(22,.95),(34,.92),(40,.87),(49,.93),(62,.97),(69,.83),(71.7,.54),(73,.82),(76,1.),(82,.87),(87,.99),(89,.82),(91,.71),(97,1.),(106,1.)])[:,None]
def cue(at,source,d,g=1.):
    a=load(P.parent/'foley/foley.wav',source,d,af='lowpass=f=3100')
    v=np.arange(len(a))/R
    add(y,at,a*(env(v,0,.05)*env(v,d,d-.18))[:,None],g)
cue(.51,64.89,1.7,.55)
cue(18.49,64.841,1.849,.61)
cue(43.37,13.69,1.52,.43)
cue(74.87,64.89,1.88,.68)
for when,f,dur,level in [(0,54.35,13,-32.6),(6.8,68.5,12.5,-33.),(12.75,51.14,14.1,-31.5),(25.2,45.42,11.,-33.8),(35.,54.33,11.5,-33.1),(40,67.9,11,-34.2),(47.7,51.12,10,-36.),(63,45.65,9.,-34.7),(71,54.57,7.,-37.),(88.7,51.31,10.7,-37.5),(96,45.42,11.7,-34.3)]:
    u=np.arange(round(dur*R))/R
    a=2*np.pi*f*u
    s=.62*np.sin(a)+.214*np.sin(a*2.002+.05*np.cos(u*4.1))+.145*np.sin(a*1.012)+.044*np.sin(a*3.046)
    s+=.096*air(len(s),33,117)
    s*=env(u,0,dur*.37)*env(u,dur,dur*.61)
    add(y,when,gain(pan(s,rng.uniform(-.3,.3)),level))
for offset,volume in [(8.47,-37.1),(18.43,-36.8),(40.5,-34.9),(68.94,-38.3),(100.57,-36.5)]:
    u=np.arange(int(R*2.6))/R
    z=air(len(u),43,214)*env(u,0,.87)*env(u,2.6,.93)
    add(y,offset-.37,pan(gain(z,volume),-.08))
y*=(env(t,0,.35)*env(t,107.92,106.08))[:,None]
y*=min(.90/peak(y),1.36)
assert np.all(np.isfinite(y))
print('Peak, rms dB',20*np.log10([peak(y),power(y)]))
sp.run([ff,'-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-c:a','pcm_s24le',P/'mix.wav'],input=y.astype('<f4').tobytes(),check=True)
