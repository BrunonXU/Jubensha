"""108s private editorial audition. Foley and original suspended piano, one contiguous local radio cue."""
from yard_sound import load,add,gain,peak,power,pan,env,air,drip,sound_at,ff,P,ROOT,R
from picture_lock import END,W
import numpy as np,subprocess as sp
rng=np.random.default_rng(1029)
n=END*R;sec=np.arange(n,dtype='f4')/R
def z():return np.zeros((n,2),np.float32)
def curve(knots):return np.interp(sec,*zip(*knots)).astype('f4')
def move(y,when,clip,level=1.,length=.068):
    u=np.arange(len(clip))/R;w=env(u,0,length)*env(u,u[-1],u[-1]-length)
    add(y,when,clip*w[:,None],level)
def space(y,ratio=.17):
    # Slightly asymmetrical diffuse room impulse without a pristine long echo.
    out=np.empty_like(y)
    for side in range(2):
        t=np.arange(round(R*2.92))/R
        h=rng.normal(size=len(t))*env(t,.013,.068)*np.exp(-2.95*t)
        h=np.convolve(h,np.array([.03,.14,.23,.2,.22,.14,.04]),'same')
        h/=np.sqrt(np.sum(h*h))
        # Overlap-add, keeping the CPU scratch allocation small.
        block=R*6;S=2**19;hf=np.fft.rfft(h,n=S)
        out[:,side]=0
        for i in range(0,n,block):
            t0=y[i:i+block,side]*.74+y[i:i+block,1-side]*.26
            b=np.fft.irfft(np.fft.rfft(t0,n=S)*hf,n=S)
            j=min(len(b),n-i);out[i:i+j,side]+=b[:j]*ratio
    return y+out

def weather():
    x=z()
    q=load(ROOT/'等雨停-雨声版.mp4',af='highpass=f=116,lowpass=f=4060,lowpass=f=5490')
    for i in range(11):
        a=q[:,::-1] if i%2 else q
        if i%3==2:a=a[::-1,:]
        move(x,i*10.6,a[:R*13],1.,2.35)
    for j in range(2):
        for i in range(9):
            u=air(R*16,38,210)
            tone=air(R*16,100,854)
            move(x,i*13.,pan(.016*u+.006*tone,(j-.5)*.93),.77,2.2)
    for i in range(980):
        sound_at(x,rng.uniform(.0,107.4),drip(False),rng.uniform(-.8,.83),rng.uniform(-53,-33))
    for a in (.92,2.1,5.7,13.45,19.7,20.88,26.71,31.3,33.48,37.67,41.42,48.41,49.13,56,67.52,70.9,73.65,88.96,94.92,96.88,97.15,100.47,106.52):
        sound_at(x,a,drip(True),-.48,rng.uniform(-39,-30))
    level=curve([(0,-27.3),(3.87,-28.7),(5.6,-34.6),(13,-35),(16,-38),(20.6,-30.6),(25.9,-30),(32,-32),(36,-32),(38,-36),(42.8,-36),(46,-32),(50,-31),(53.3,-34.2),(65,-35.3),(69,-30.5),(73.8,-29.8),(78,-34),(85,-34),(88,-33),(91,-36),(94,-35.2),(96,-30.3),(100,-31.9),(102,-34.7),(106,-35),(108,-37)])
    return x*(10**(level/20)/power(x))[:,None]
def fo():
    y=z()
    def cue(a,orig,dur,g=1.,flip=False):
        q=load(P/'foley/foley.wav',orig,dur)
        move(y,a,q[:,::-1] if flip else q,g,.029)
    cue(3.64,7.5,2.43,.66)
    cue(5.79,10.4,2.73,.82)
    cue(8.08,13.68,2.21,.79)
    cue(12.08,20,3.28,.66)
    cue(15.01,28.83,3.2,.65)
    cue(16.05,33.28,8.28,.97)
    move(y,25.76,load(P/'foley/swing.wav',0,6.45)[:,::-1],1.12)
    cue(36.54,13.67,1.94,.64,True)
    cue(41.02,25.44,1.52,.58,True)
    cue(47.65,64.77,5.08,.89)
    tea=load(P/'foley/tea.wav')
    a=np.arange(len(tea))/R
    mul=np.interp(a,[0,2.6,2.79,5.74,6,8.7,11,12,12.41,16],[.71,.71,1.24,1.13,.76,.93,1.,2.13,1.32,1.])
    move(y,52,tea*mul[:,None],1.42)
    cue(67.77,20,3.18,.56,True)
    cue(71.8,66.6,3.37,.93,True)
    move(y,94.65,load(P/'foley/swing.wav',0,5.17)[:,::-1],.61)
    cue(99.62,95.66,3.52,.66)
    return space(y,.13)
def music():
    # Sparse original score in the same tuning as the pre-existing radio passage.
    m=z();ref=435.
    def key(at,midi,v,dur=4.9):
        f=ref*2**((midi-69)/12)
        u=np.arange(round(dur*R))/R
        q=np.zeros(len(u))
        for p,g,d in [(1,1.,1),(2,.37,1.3),(3,.156,1.8),(4,.093,2.8),(5,.049,4.6),(7,.024,5.7)]:
            phase=rng.uniform(-.15,.15)
            arg=2*np.pi*f*p*(1+.000064*p**2)*u
            q+=g*(.56*np.sin(arg+phase)+.44*np.sin(arg*1.00126+phase))*np.exp(-u*(.52+f*.00077)*d)
        q+=.015*air(len(q),380,3100)*np.exp(-u*21)
        q*=env(u,0,.021 if midi>55 else .036)*env(u,dur,dur-.66)
        add(m,at,pan(q,.016*(midi-56)),v)
    def strings(at,notes,dur,volume):
        u=np.arange(round(dur*R))/R
        for j,midi in enumerate(notes):
            f=ref*2**((midi-69)/12)
            a=2*np.pi*f*u+rng.uniform(-1.3,1.3)
            q=.55*np.sin(a+.11*np.sin(2*np.pi*4.9*u))+ .38*np.sin(a*1.0031+.9)+.14*np.sin(2*a*1.00018+.42)
            q+=.086*np.sin(3*a-.7)+.028*np.sin(5*a+.8)
            q*=env(u,0,dur*.34)*env(u,dur,dur*.61)*(.86+.13*np.cos(2.28*u+j))
            add(m,at,pan(q,(j%3-1)*.385),volume/(1+.21*j))
    for a,nn,d,v in [
     (.5,[39,46],12.7,.167),(7.8,[34,46,53],10,.21),(16.98,[39,49,58],12,.208),
     (24.7,[35,42,54,58],11.52,.226),(31.18,[42,49,56],10.41,.18),
     (37.36,[32,44,51,58],10.12,.204),(43.28,[34,41,49,53],11,.201),
     (53,[39,46,54],8.45,.119),(60.89,[35,42,54],9.15,.124),
     (66.31,[37,44,53,56],8.95,.195),(71.18,[42,49,54,58,61],6.52,.263),
     (95.89,[35,42,54],8.23,.124),(99.6,[42,49,58],7.47,.16)]:
        strings(a,nn,d,v)
    for a,f,v in [(2.7,61,.31),(5.2,58,.30),(8.76,51,.34),(11.1,54,.29),(14.12,53,.18),(20.04,46,.32),
        (21.84,61,.42),(23.18,58,.38),(26.15,54,.35),(28.57,47,.28),(31.84,66,.36),(32.18,61,.44),(34.15,58,.37),(36.15,54,.29),
        (39.84,44,.34),(42.43,51,.3),(45.14,61,.35),(47.31,58,.32),(50.4,53,.26),
        (53.13,51,.2),(57.17,58,.136),(60.31,61,.16),(64.66,54,.24),(67.69,49,.27),(69.01,56,.25),(70.65,61,.21),
        (72.43,65,.30),(73.96,66,.26),(75.01,54,.17),(97.02,61,.285),(99.42,58,.29),(102.96,54,.27),(103.07,61,.18)]:
        key(a,f,v)
    m=space(m,.58)
    m*=curve([(0,.63),(16,.59),(24,1.),(36,.94),(47,.97),(51,.75),(55,.55),(65,.58),(71,1.02),(75,1.12),(77.9,0.),(96,0.),(97,.68),(105,.86),(108,0.)])[:,None]
    return gain(m,-30.4)
def radio():
    out=z()
    q=load(ROOT/'studio/sound/JVKE-127-140.wav',duration=13)
    u=np.arange(len(q))/R
    q*= (env(u,0,.63)*env(u,13,12.29))[:,None]
    add(out,75.,gain(q,-22.55))
    return space(out,.114)
def compose():
    y=weather()+fo()+music()+radio()
    y*=(env(sec,0,.41)*env(sec,107.94,105.87))[:,None]
    y*=min(1.57,.93/peak(y))
    y=np.tanh(y*.969).astype('<f4')
    assert np.isfinite(y).all()
    print('stereo peak, RMS',np.round(20*np.log10([peak(y),power(y)]),2))
    print('RMS / 3s',np.round([20*np.log10(power(k)) for k in np.split(y,36)],1))
    sp.run([ff,'-nostdin','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-c:a','pcm_s24le',W/'film-master.wav'],input=y.tobytes(),check=True)
if __name__=='__main__':compose()
