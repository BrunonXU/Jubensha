"""Short original arrangement for room, rain, six resonances and two bowed notes."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
import numpy as np,subprocess as sp
from yard_sound import load,gain,power,peak,env,air,pan,add,ff,R
from script import lines
N=R*20;t=np.arange(N)/R
def amp(p):return np.interp(t,*zip(*p))[:,None]
dry=load(P.parent/'foley/six.wav',duration=20)
rain=load(P.parent.parent/'等雨停-雨声版.mp4',duration=16,af='highpass=f=129,lowpass=f=5510')
pad=np.zeros((N,2))
for i,(delay,wing) in enumerate([(0,1),(11,-1)]):
    v=t[:len(rain)]
    add(pad,delay,rain[:,::wing]*(env(v,0,2.5 if i else 1.3)*env(v,15.65,12.3))[:,None])
vol=amp([(0,-41),(.51,-41),(1.96,-33),(2.75,-35),(5.98,-34),(7.51,-31),(8.4,-36),(10,-34),(11.15,-40),(11.6,-34),(13.22,-37),(14.44,-52),(15.02,-46),(17.21,-33),(19.57,-37),(20,-42)])
rain=.75*pad*(10**(vol/20))/power(pad)
room=np.zeros_like(rain)
def breath(f0,at,d,db,p,jitter=0.):
    x=np.arange(round(R*d))/R;f=f0*(1.-jitter*.014*env(x,0,d*.8))
    q=2*np.pi*np.cumsum(f*(1+.0016*np.sin(x*3.8)))/R
    q=.81*np.sin(q)+.266*np.sin(2.011*q)+.14*np.sin(2.998*q+.6)+.072*np.sin(4.98*q+.3)+.221*np.sin(q*.994+.76)
    q=q*(.74+.16*np.cos(x*2.81)+.045*air(len(q),12,80))*env(x,0,d*.38)*env(x,d,d*.59)
    add(room,at,gain(pan(q,p),db))
breath(65.34,0.,8.75,-36.,.06)
breath(97.81,.34,6.8,-39.7,-.16)
breath(68.93,4.07,6.12,-36.,.15,1.)
breath(49.05,6.93,7.96,-32.,-.03)
breath(130.5,8.45,5.88,-38.5,.32)
breath(123.04,9.13,5.22,-37.,-.27)
breath(65.35,14.51,5.47,-33.5,.0)
breath(97.74,14.92,5.02,-37.5,.15)
breath(194.62,15.5,4.42,-42.1,-.215)
for i in range(2):room[:,i]+=gain(air(N,52,230),-42.)
wet=np.zeros_like(room)
for k in range(54):
    lag=.026+.00912*k+.0019*np.sin(k)
    add(wet,lag,dry[:,::-1] if k%2 else dry,.079*np.exp(-lag*7.6)*(1 if k%3 else -1))
pos=amp([(0,.98),(1.9,1.05),(2.53,.64),(6.39,.64),(7.4,1.65),(9.5,1.2),(11.26,1.57),(12.99,.9),(14.19,.6),(16.1,.67),(20,1.)])
y=rain+room*amp([(0,1),(11.4,.97),(13.5,.67),(14.55,.18),(14.9,.28),(15.92,1.),(19.3,1.)])+dry*pos+wet
y*=(env(t,0,.33)*env(t,19.98,19.32))[:,None]
y*=min(.755/peak(y),10**(-23.8/20)/power(y))
out=P.parent/'第六声-概念样片.mp4'
print('dB peak, rms',20*np.log10([peak(y),power(y)]))
sp.run([ff,'-nostdin','-v','error','-y','-i',P/'silent.mp4','-f','f32le','-ac','2','-ar','48000','-i','pipe:0','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-metadata','title=第六声 · 雾雨酒馆','-movflags','+faststart',out],input=y.astype('<f4').tobytes(),check=True)
print(out)
