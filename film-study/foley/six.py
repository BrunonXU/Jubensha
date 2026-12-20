"""Six, a first-person effects stem. 20.000 s from picture zero.
Rebuild with python -B six.py, verify with python -B six.py --check.
Uses only the local foley.py DSP functions and NumPy. No recording inputs.
"""
from pathlib import Path
import hashlib
import io
import sys
import wave

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from foley import (SR, R, ns, t, pad, rms, peak, db, lin, scale, add, fade,
                   colour, air, granular, env, smooth_noise, mode_hit, pulse,
                   stage, rooms, convolve)
import numpy as np

OUT = HERE / 'six.wav'
N = 20 * SR
# time, panorama, cavity, split rim modes, damping, shell/board, RMS of first 100 ms
VOICES = [
    ( 2.70, -.71, 402, 1036, 1105, 1.08, .75, -26.8),
    ( 3.50, -.36, 371,  976, 1018,  .87, .66, -27.3),
    ( 4.30, -.02, 452, 1153, 1210,  .98, .81, -26.9),
    ( 5.10,  .35, 394, 1019, 1077,  .92, .63, -27.2),
    ( 5.90,  .70, 427, 1088, 1126, 1.07, .74, -26.9),
    (14.60,  .00, 387, 1028, 1093, 1.09, .66, -28.3),
]


def unit(x):
    return x / max(1.e-14, rms(x))


def filtered(x, lo, hi, resonances=()):
    # No wraparound at the front of a recorded contact.
    n = ns(.055)
    return colour(np.pad(x, n), lo, hi, resonances)[n:-n]


def arc(tt, *points):
    p, a = np.array(points).T
    i = np.clip(np.searchsorted(p, tt)-1, 0, len(p)-2)
    u = np.clip((tt-p[i])/(p[i+1]-p[i]), 0., 1.)
    return a[i] + (a[i+1]-a[i])*u*u*(3.-2.*u)


def jitter(tt, rate, amount):
    return np.clip(1. + amount*smooth_noise(len(tt),rate), .44, 1.64)


def pressure():
    # Paper very near both ears. Low, correlated contact noise narrows and
    # releases. The one draw of breath opens out to a much brighter air edge.
    s = 2.2
    tt = t(s)
    cover = arc(tt,(0,0),(.28,.61),(.57,.87),(.85,.72),(1.09,.83),
                (1.51,.54),(1.89,.16),(2.20,0))
    rub = arc(tt,(0,0),(.26,.07),(.42,.45),(.51,.30),(.76,.11),
              (1.18,.16),(1.51,.52),(1.61,.23),(1.75,.25),(2.03,0))
    body = air(s,55,304,[(93,19,.69),(143,35,1.),(243,58,.47)])
    core = .88*body*cover*jitter(tt,7,.074)
    skin = unit(granular(s,107,1280,2750,[(239,62,.79),(564,167,.63)],.62))
    texture = unit(granular(s,560,3380,6830,[(1012,241,.8),(1770,355,.53)],.54))
    x = core + (.49*skin+.18*texture*tt/s)*rub
    side = (.31*air(s,118,681)+.16*air(s,810,2250))*rub
    contact = np.stack([x+side,x-side],axis=1)
    intake = arc(tt,(.42,0),(.65,.14),(.97,.62),(1.21,.92),(1.40,1),
                 (1.64,.81),(1.91,.37),(2.08,.12),(2.2,0))
    opening = arc(tt,(.50,0),(1.19,.23),(1.79,.88),(2.20,1.))
    flow = air(s,152,1350,[(469,131,.8),(821,216,.51)])
    airways = air(s,411,2940,[(816,142,.85),(1397,313,.67),(2183,272,.31)])
    throat = air(s,1986,6384,[(2735,512,1.),(4680,515,.51)])
    # Aperiodic, unvoiced inspiration. No pitched voice or heartbeat.
    breath = ((1-.72*opening)*flow+(.32+.51*opening)*airways+
              .27*opening**1.4*throat)*intake*jitter(tt,13,.072)*jitter(tt,48,.045)
    return scale(contact,lin(-25.5)), scale(fade(breath,.1,.1),lin(-25.7))


def strike(i):
    at, pan, cavity, f1, f2, dwell, glaze, target = VOICES[i]
    inner = i == 5
    x = pad(.61)
    # Common tabletop flexures. Weight and striking point vary by object.
    board = [(114,.34,.057),(174,.89,.049),(258,.69,.038),(339,.39,.033),
             (491,.35,.024),(674,.26,.017),(990,.11,.012),(1459,.067,.008)]
    rim = [(f1,.86,.082),(f2,.43,.067),(f1*1.79,.29,.048),
           (f2*2.36,.23,.029),(f1*3.28,.15,.018),(f2*4.37,.084,.012)]
    shell = [(f,a,d*dwell) for f,a,d in rim]
    contact = .0044 if inner else .0027
    add(x,0.,mode_hit(.44,board,contact,.003),.89)
    add(x,.0003,pulse(.27,125,1124,.022,contact),.47)
    add(x,.0006,mode_hit(.6,shell,contact*.64,.0015),glaze)
    add(x,.001,pulse(.13,614,4490,.009,contact*.61),.37)
    add(x,.0013,pulse(.30,234,993,.044,contact*1.47,
                      [(cavity,59,1.),(cavity*1.53,86,.36)]),.61)
    # A very short rock on the ring foot, never a second count.
    edge = (.012,.017,.009,.015,.011,.014)[i]
    add(x,edge,mode_hit(.34,board,.002,.003),.22)
    add(x,edge+.0004,mode_hit(.46,shell,.0018,.002),glaze*.37)
    add(x,edge+.0009,pulse(.12,308,2930,.008,.002),.14)
    if inner:
        # Same timbre without the room's lateral image. A held, muted foot
        # transmits more of the low mids through contact than through air.
        dry = filtered(x,60,3350)
        dry += .47*filtered(x,102,715,[(272,90,.66),(407,128,.72)])
        stereo = stage(fade(dry,.0035,.02),0.,'tavern',.018)
    else:
        # Let more of the glaze through on each successive contact.
        dry = filtered(x,54,(1740,2450,3190,4080,5430)[i])
        stereo = stage(fade(dry,.0017,.02),pan,'tavern',.238-.008*i)
    stereo *= lin(target)/rms(stereo[:ns(.1)])
    return stereo, dry


def page():
    # Thumb, a broad sheet bending over its spine, then one landing.
    s = .99
    tt = t(s)
    y = pad(s)
    v = arc(tt,(0,0),(.067,.19),(.125,.39),(.17,.24),(.272,.52),(.35,.82),
            (.424,.62),(.47,.19),(.532,.28),(.58,.47),(.661,.18),(.77,.07),(.94,0))
    edge = arc(tt,(0,0),(.055,.19),(.123,.84),(.237,.39),(.313,.75),
               (.39,.91),(.46,.22),(.56,.45),(.608,.16),(.73,0))
    fold = granular(s,158,2430,5760,[(359,108,.93),(727,160,.94),(1296,184,.56)],.69)
    slip = granular(s,1015,9240,11950,[(1964,455,.81),(4193,782,.62)],.59)
    y += (.91*fold*v+.66*slip*edge)*jitter(tt,38,.115)
    for mark,level in ((.053,.10),(.112,.16),(.164,.14),(.258,.19),(.291,.13),
                       (.345,.21),(.401,.22),(.49,.11),(.555,.24),(.574,.13),(.697,.08)):
        add(y,mark,pulse(.078,R.uniform(651,1220),R.uniform(4160,8032),
                         R.uniform(.006,.013),.0014),level)
    add(y,.29,pulse(.25,193,840,.062,.03),.28)
    add(y,.547,pulse(.31,138,1333,.047,.004),.51)
    add(y,.559,mode_hit(.29,[(191,.6,.038),(312,.45,.034),(535,.28,.023)],.006),.17)
    return stage(y,(.26,-.28),'tavern',.102)


def talisman():
    # A much lighter strip than the page. One loose edge peels, bends, and
    # slips away. No book impact or sustained wind built into the track.
    s = .85
    tt = t(s)
    drag = arc(tt,(0,0),(.032,.09),(.114,.27),(.181,.82),(.209,.59),
               (.249,.25),(.306,.34),(.359,.22),(.468,.12),(.71,0))
    flick = arc(tt,(0,0),(.08,.14),(.139,.08),(.176,.37),(.216,.91),
                (.267,.41),(.293,.14),(.36,.32),(.412,.15),(.531,.06),(.76,0))
    thin = granular(s,597,4690,7660,[(1126,237,.83),(2075,424,.72)],.82)
    crackle = granular(s,2130,10540,13930,[(3411,612,.64),(5743,909,.51)],.61)
    y = (.82*thin*drag+.59*crackle*flick)*jitter(tt,47,.112)
    for at,gain in ((.097,.11),(.144,.16),(.188,.21),(.206,.16),(.269,.11),(.353,.086)):
        add(y,at,pulse(.067,1153,8034,.0074,.001),gain)
    add(y,.135,pulse(.33,289,1920,.042,.024,[(566,104,.75),(947,136,.45)]),.41)
    return stage(y,(-.14,.47),'tavern',.137)

def afterimage(dry):
    # Feed the actual sixth contact into a darkening diffuse response.
    # No extra hit, pad, or environmental noise in the last three seconds.
    sec = 5.40
    tt = t(sec)
    response = pad(sec,True)
    for lo,hi,life,amp,shared in ((104,527,1.51,.85,.94),
                                 (509,1360,1.13,.36,.78),
                                 (1370,2940,.62,.13,.47)):
        mono = air(sec,lo,hi)
        both = arc(tt,(.006,0),(.15,.44),(.48,1.0),(1.05,.93),
                   (1.95,.66),(2.53,.56),(3.44,.46),(4.06,.34),(5.35,0))
        shape = amp*np.exp(-tt/life)*both
        for ear in (0,1):
            scatter = shared*mono+np.sqrt(1.-shared**2)*air(sec,lo,hi)
            response[:,ear] += shape*scatter
    x = np.column_stack([convolve(dry,response[:,ear])[:len(tt)] for ear in (0,1)])
    for track in x.T:
        fade(track,.03,.63)
    return x*(lin(-42.6)/rms(x[ns(.32):ns(.74)]))


def compose():
    R.bit_generator.state = np.random.default_rng(647829).bit_generator.state
    rooms.cache_clear()
    rooms('tavern')
    mix = pad(20.,True)
    covered, inhale = pressure()
    add(mix,.30,covered)
    add(mix,.30,stage(inhale,.018,'tavern',.056))
    for i,voice in enumerate(VOICES):
        sound,dry = strike(i)
        add(mix,voice[0],sound)
    add(mix,7.80,scale(page(),lin(-17.6)))
    add(mix,11.10,scale(talisman(),lin(-20.6)))
    add(mix,14.60,afterimage(dry))
    return mix


def level(x,a,b):
    return db(rms(x[ns(a):ns(b)]))


def inspect(x):
    assert x.shape==(N,2) and np.isfinite(x).all()
    print('peak / RMS dBFS:',round(db(peak(x)),2),round(db(rms(x)),2))
    sides,early,crests,centres = [],[],[],[]
    print('cue       sec   peak    rms    R/L    mono   corr  centroid')
    cues = [('paper',.3,2.5)]+[('tap'+str(i+1),v[0],v[0]+.1) for i,v in enumerate(VOICES)]
    cues += [('page',7.8,8.64),('slip',11.1,11.72),('tail',17.,20.)]
    for name,a,b in cues:
        part = x[ns(a):ns(b)]
        pan = db(rms(part[:,1])/rms(part[:,0]))
        mono = db(rms(part.mean(axis=1))/rms(part))
        corr = np.corrcoef(part.T)[0,1]
        spectrum = np.abs(np.fft.rfft(part,axis=0))**2
        hz = np.fft.rfftfreq(len(part),1/SR)
        centre = np.average(hz,weights=spectrum.sum(axis=1))
        print(f'{name:7} {a:6.2f} {db(peak(part)):6.2f} {db(rms(part)):6.2f}'
              f' {pan:6.2f} {mono:6.2f} {corr:6.3f}  {centre:6.1f}')
        assert mono>-2.24 and abs(np.mean(part))<.00075
        if name.startswith('tap'):
            assert ns(.001)<=np.argmax(np.abs(part).max(axis=1))<ns(.042)
            assert peak(part[:ns(.024)])>lin(-25)
            sides.append(pan)
            early.append(db(rms(part)))
            crests.append(db(peak(part)))
            centres.append(centre)
    tail = [round(level(x,i,i+1.),1) for i in (15.,16.,17.,18.,19.)]
    print('last 5 seconds dBFS RMS', tail)
    assert np.all(np.diff(tail)<-1.) and -68<tail[2]<-50 and tail[-1]<-68
    assert np.all(np.diff(sides[:5])>1.68) and sides[0]<-5. and sides[4]>5.
    assert abs(sides[5])<.08 and np.corrcoef(x[ns(14.6):ns(14.7)].T)[0,1]>.995
    assert np.ptp(early[:5])<1. and max(early[:5])-2.1<early[5]<min(early[:5])
    assert crests[5]<np.mean(crests[:5])+.25
    assert np.mean(centres[:2])<np.mean(centres[3:5])
    assert level(x,.37,.7)<level(x,1.21,1.77)
    assert -18.<db(peak(x))<-10. and abs(x.mean())<1e-5
    assert peak(x[-ns(.05):])<lin(-95)
    for a,b in ((0,.30),(7.48,7.8),(9.8,11.1),(13.,14.60)):
        assert np.count_nonzero(x[ns(a):ns(b)])==0


def encode(x):
    # TPDF at 24 bit on occupied samples only. Keep true rests at zero.
    x[np.abs(x)<1.e-8]=0.
    dither=(R.random(x.shape)-R.random(x.shape))*(x!=0.)
    q = np.rint(x*(1<<23)+dither).astype('<i4')
    assert np.max(np.abs(q))<1<<23
    buf=io.BytesIO()
    with wave.open(buf,'wb') as f:
        f.setparams((2,3,SR,N,'NONE','none'))
        f.writeframes(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    return buf.getvalue()


def verify(data):
    with wave.open(io.BytesIO(data),'rb') as f:
        assert f.getparams()[:4]==(2,3,48000,960000)
        raw=f.readframes(N)
        assert len(raw)==N*6 and not f.readframes(1)
    a=np.frombuffer(raw,'u1').reshape(-1,3).astype(np.int32)
    x=((a[:,0]<<8)|(a[:,1]<<16)|(a[:,2]<<24)).reshape(-1,2).astype(float)/2**31
    inspect(x)
    print('WAV SHA-256',hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        verify(OUT.read_bytes())
    elif len(sys.argv)==1:
        data=encode(compose())
        verify(data)
        if OUT.exists():
            if OUT.read_bytes()!=data:
                raise SystemExit('Existing six.wav is different. Preserve it before rebuilding.')
        else:
            with OUT.open('xb') as dst:
                dst.write(data)
        assert OUT.read_bytes()==data
        print(OUT)
    else:
        raise SystemExit('python -B six.py [--check]')
