"""Tea sample sound mix, indoor rain and the foley recorded for this shot."""
from yard_sound import *
def mix():
    foley=load(P/'foley/tea.wav',af='highpass=f=70,lowpass=f=7100')
    # Reduce the sleeve movement so that the porcelain has some space.
    g=np.interp(t,[0,2.59,2.78,3.14,4.61,5.75,6.,7.48,8.,9.2,11.91,12.12,13.,16],
                  [.62,.59,1.12,1.13,1.06,1.06,.74,.86,.89,.95,1.5,1.98,1.37,1.37])
    dry=foley*g[:,None]
    bed=load(ROOT/'等雨停-雨声版.mp4',af='highpass=f=154,lowpass=f=3420,lowpass=f=3690')
    # Domestic room, real-time distance to a window, low air through the eaves.
    sound=gain(bed[:N],-36.4)*(.91+.085*np.cos(t*1.81)+.15*np.sin(.82*t)+.17*env(t,11.,14.))[:,None]
    common=air(N,45,167)
    for j in range(2):
        sound[:,j]+=gain(common+.39*air(N,56,161),-38.4)*(.96+.14*np.sin(.53*t)+.084*np.cos(t*1.3))
        sound[:,j]+=gain(air(N,130,668),-43.55)*(.94+.13*np.sin(.95*t+.45*j))
    for j in range(113):
        sound_at(sound,rng.uniform(.02,15.87),drip(False),rng.uniform(-.83,.42),rng.uniform(-56.,-42.2))
    for when,level in ((.73,-38),(3.74,-41),(7.16,-38.8),(10.35,-40.5),(13.91,-37.7),(14.11,-43.8),(15.23,-40.)):
        sound_at(sound,when,drip(True),-.55,level)
    sound+=dry
    for j in range(33):
        dt=.0085+j*.00621+rng.uniform(.001,.004)
        add(sound,dt,dry[:,::-1] if j%2 else dry,(-1 if j%3==0 else 1)*.094*np.exp(-dt*17.))
    out=gain(sound,-27.1)
    out*=min(1.,.75/peak(out))
    out*=(env(t,0,.271)*env(t,16,15.49))[:,None]
    assert np.all(np.isfinite(out)) and out.shape==(768000,2)
    print('peak/RMS dB',np.round(20*np.log10([peak(out),power(out)]),2))
    print('each second dB',np.round([20*np.log10(power(x)) for x in np.split(out,16)],1))
    return out
if __name__=='__main__':
    x=mix()
    sp.run([ff,'-hide_banner','-loglevel','error','-y','-i',W/'tea-silent.mp4',
            '-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k',
            '-metadata','title=留门 · 递茶','-movflags','+faststart',P/'留门-递茶-16秒.mp4'],input=x.astype('<f4').tobytes(),check=True)
