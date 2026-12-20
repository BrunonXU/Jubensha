"""Two local sound mixes for the same 384-frame recce. No music in the natural version."""
from pathlib import Path
import numpy as np
import subprocess as sp
P=Path(__file__).resolve().parent;ROOT=P.parent
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
W=P/'work';R=48000;N=16*R
rng=np.random.default_rng(718)
t=np.arange(N)/R
def load(file,ss=0,duration=16,af='anull'):
    raw=sp.check_output([ff,'-v','error','-ss',str(ss),'-i',file,'-t',str(duration),'-vn','-af',af,'-ar',str(R),'-ac','2','-f','f32le','pipe:1'])
    return np.frombuffer(raw,'<f4').reshape(-1,2).astype(float)
def env(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def add(z,at,y,g=1.):
    i=round(at*R);l=min(len(y),len(z)-i)
    z[i:i+l]+=y[:l]*g
def peak(y):return np.abs(y).max()
def power(y):return np.sqrt((y*y).mean())
def gain(y,db):return y*10**(db/20)/max(power(y),.00000001)
def air(n,lo,hi):
    x=rng.normal(size=n)
    f=np.fft.rfftfreq(n,1./R)
    return gain(np.fft.irfft(np.fft.rfft(x)*(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**2),n),0)
def pan(y,p):
    z=np.array([y*np.sqrt(1-p),y*np.sqrt(1+p)]).T
    i=round(abs(p)*R*.00052)
    if i>0:
        c=1 if p<0 else 0
        z[:,c]=np.roll(z[:,c],i);z[:i,c]=0
    return z
def sound_at(z,when,s,p,level):
    yy=s*(10**(level/20)/peak(s))
    add(z,when,pan(yy,p))
    for dt,factor in ((.019,.16),(.031,.11),(.053,.09),(.122,.035)):
        add(z,when+dt,pan(yy,-p*.7),factor)
def drip(metal):
    d=np.arange(round(.37*R))/R
    a=air(len(d),530,8900)*np.exp(-d*181)
    hz=rng.uniform(510,880) if metal else rng.uniform(1080,2450)
    x=np.sin(np.pi*2*hz*(d+.26*(d-.004*(1-np.exp(-d/.004)))))*np.exp(-d*148)
    y=.57*a+.32*x
    if metal:
        for i,f in enumerate([519,858,1592,1889,2319,3458]):
            y+=.124*np.sin(d*6.283*f+1.6*i)*np.exp(-d*(18+6*i))
    return y*env(d,0,.00068)
def place():
    y=load(ROOT/'等雨停-雨声版.mp4',af='highpass=f=145,lowpass=f=5050')
    z=gain(y[:N],-38.2)*(.85+.19*np.cos(t*1.08)+.23*env(t,2.8,7.1))[:,None]
    # Under the roof, an almost stationary low road / air sound, and a hint of breeze outside.
    broad=air(N,38,185)
    for i in range(2):
        z[:,i]+=gain(broad+.41*air(N,39,195),-36.3)*(.83+.18*np.sin(.78*t)+.23*np.cos(t*.31))
        z[:,i]+=gain(air(N,102,767),-42.6)*(.93+.15*np.sin(2*t+i)+.17*np.cos(1.59*t))
    for k in range(267):
        start=rng.random()*15.8
        s=drip(False)
        sound_at(z,start,s,rng.uniform(-.94,.94),rng.uniform(-49,-34))
    for at,v in ((.54,-32),(2.21,-34),(5.93,-35),(7.44,-29),(10.96,-31),(11.27,-34),(14.27,-30)):
        sound_at(z,at,drip(True),-.65,v)
    # Offscreen wood flex first, attenuated since the gate itself never opens.
    hinge=load(P/'foley/foley.wav',7.6,2.02,af='lowpass=f=1750')
    add(z,2.41,hinge,.39)
    # The new rope stem was placed at left. Mirror it for the right hand branch.
    rope=load(P/'foley/swing.wav')[:,::-1]
    # Move a few contact points into time with the actual pendulum reversals.
    for first,last,target,g in ((.85,2.39,5.12,.9),(2.415,3.975,6.42,1.06),(4.,6.40,7.74,1.01),(2.415,3.975,10.13,.67),(.85,2.39,12.61,.31)):
        q=rope[round(first*R):round(last*R)]
        v=np.arange(len(q))/R
        add(z,target,q*(env(v,0,.032)*env(v,v[-1],v[-1]-.11))[:,None],g)
    # Rain and the house continue underneath from first to last frame.
    return gain(z,-26.6)
def radio():
    # One contiguous passage, heard through the open door from a small indoor radio.
    q=load(ROOT/'studio/sound/JVKE-127-140.wav',af='highpass=f=180,lowpass=f=4300,lowpass=f=4400')
    u=np.arange(len(q))/R
    left=pan(q.mean(axis=1),-.285)
    s=(left*.79+q*.21)*(env(u,0,1.53)*env(u,13,11.62)*(.51+.49*env(u,3.,8.)))[:,None]
    out=np.zeros((N,2));add(out,1.3,s)
    for i in range(48):
        delay=.024+i*.008+rng.uniform(-.003,.003)
        add(out,1.3+delay,s[:,::-1] if i%2 else s,((-1)**i)*np.exp(-delay*10)*.116)
    return gain(out,-26.9)
def write(y,name):
    y=y*(env(t,0,.244)*env(t,16,15.54))[:,None]
    y*=min(1.,.78/peak(y))
    print(name,'peak, rms',np.round(20*np.log10([peak(y),power(y)]),1),'1s window',np.round([20*np.log10(power(j)) for j in np.split(y,16)],1))
    assert np.all(np.isfinite(y)) and power(y[:,-1])>.01 and power(y[:,0])>.01
    sp.run([ff,'-hide_banner','-loglevel','error','-y','-i',W/'yard-silent.mp4','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',P/name],input=y.astype('<f4').tobytes(),check=True)
if __name__=='__main__':
    y=place()
    write(y,'留门-16秒.mp4')
    write(.84*y+radio(),'留门-16秒-电台试听.mp4')
