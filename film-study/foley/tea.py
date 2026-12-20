"""The tea handoff. Rebuild with 'python -B tea.py' next to foley.py.
No reference recording, music, rain, dialogue or sound library. 48 kHz stereo.
All offsets are seconds from picture zero. 13.30 to 16.00 is digital silence.
"""
from pathlib import Path
import sys
import wave
import hashlib

# foley.py only runs its 102-second job as a standalone program.
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import foley as ac
from foley import (SR, R, ns, t, pad, rms, peak, db, lin, scale, fade, env, air,
                   smooth_noise, stage, granular, mode_hit, pulse, convolve, add, colour)
import numpy as np

PATH = HERE / 'tea.wav'
N = 16*SR

# One small, hand-damped, partly filled bowl and one table. The same mode
# frequencies recur at very different levels as the contact pressure changes.
BOWL = [(1197,.82,.033), (1268,.31,.027), (2088,.38,.023), (2531,.21,.018),
        (3180,.26,.013), (4012,.168,.010), (5598,.092,.007)]
BOARD = [(96,.24,.062), (152,.89,.042), (227,.78,.039), (333,.46,.026),
         (466,.32,.024), (711,.21,.019), (968,.117,.011), (1692,.075,.009)]

def contour(tt, points):
    points = np.array(points)
    i = np.clip(np.searchsorted(points[:,0],tt)-1,0,len(points)-2)
    x = np.clip((tt-points[i,0])/(points[i+1,0]-points[i,0]),0,1)
    return points[i,1]+x*x*(3.-2.*x)*(points[i+1,1]-points[i,1])

def unit(x):
    return x / max(rms(x),1.e-12)

def resonant(modes, damping=1., rise=.0009):
    return mode_hit(.34,[(f,a,decay*damping) for f,a,decay in modes],rise,.0007)

def loose_fibres(sec, count, low, high):
    n=ns(sec)
    y=pad(sec)
    for _ in range(count):
        start=R.integers(0,n-50)
        extent=min(n-start,int(R.uniform(.004,.043)*SR))
        pulse=R.standard_normal(extent)
        u=np.arange(extent)/extent
        y[start:start+extent] += np.sin(np.pi*u**.63)**2*pulse*R.uniform(.4,1.)
    return unit(colour(y,low,high))

def fabric(sec, contour_points, wool=False, away=False):
    """The seam and the main fold move at slightly different times."""
    tt=t(sec)
    speed=contour(tt,contour_points)
    press=contour(tt + (.035 if away else -.044),contour_points)
    if wool:
        low=air(sec,174,1210,[(298,86,.68),(487,149,.63),(815,236,.46)])
        weave=unit(granular(sec,216,2320,3820,[(651,220,.74),(1108,304,.49)],.72,.48))
        loose=loose_fibres(sec,117,790,3060)
        nap=unit(granular(sec,474,1960,1430,[(679,121,.74),(1232,390,.32)],.73))
        base=.38*low+.63*weave+.29*nap
        crease=.32*loose
    else:
        low=air(sec,169,1493,[(352,141,.6),(780,220,.48)])
        weave=unit(granular(sec,595,4490,10600,[(1190,372,.8),(2125,511,.6)],.57,.46))
        loose=loose_fibres(sec,int(92*sec),1250,6430)
        gloss=air(sec,2150,7470,[(2960,522,.74),(4910,641,.28)])
        base=(.38*low+.61*weave)*(.68+.32*speed)
        crease=(.36*loose+.14*gloss)*(.47+.53*press)
    flex=np.clip(1+.172*smooth_noise(len(tt),33)+.102*smooth_noise(len(tt),93),.36,1.67)
    y=base*speed*flex + crease*press
    return fade(np.tanh(y/(4.65*rms(y))),.044,.062)

def land():
    # A single set-down. The ring foot loads on one side, then flattens over
    # 12 ms. High modes are held short by the fingers and the weight of tea.
    y=pad(.45)
    add(y,.0000,resonant(BOARD,.86,.0019),.82)
    add(y,.0002,resonant(BOWL,1.09,.00062),.64)
    add(y,.0004,pulse(.095,435,5380,.007,.00076),.32)
    add(y,.0031,pulse(.28,103,634,.029,.0038),.44)
    add(y,.0141,resonant(BOWL,.86,.00065),.38)
    add(y,.0145,pulse(.11,321,4000,.007,.00069),.27)
    add(y,.0159,resonant(BOARD,.79,.0017),.46)
    add(y,.0247,pulse(.105,250,2430,.008,.002),.074)
    add(y,.045,pulse(.20,79,340,.036,.013),.069)
    return y

def finger(sec):
    skin=granular(sec,438,3170,6130,[(769,138,.82),(1896,293,.43)],.52)
    fold=granular(sec,1040,4870,1955,[(1496,330,.68),(2434,314,.61)],.68)
    tt=t(sec)/sec
    pressure=contour(tt,[(0,0),(.22,.33),(.38,.74),(.53,.64),(.62,1),(.81,.43),(1,0)])
    return scale((skin+.34*fold)*pressure)

def pivot():
    # Grain along an arc of 0.38 rotations. Irregular high spots excite
    # the ceramic and the table together. No steady oscillator or loud squeal.
    sec=.96
    tt=t(sec)
    motion=contour(tt,[(0,0),(.065,.12),(.112,.41),(.17,.32),(.241,.91),(.38,.37),
                       (.46,.63),(.545,.47),(.62,.31),(.751,.49),(.795,.16),
                       (.866,.15),(.924,.063),(.96,0)])
    arc=np.cumsum(motion)
    arc *= 2*np.pi*.38/arc[-1]
    p=np.zeros(len(tt))
    # Surface asperities are spaced by distance travelled rather than by time.
    for count,amount,spread in [(1190,.44,.31),(172,.81,.32),(31,1.,.23)]:
        angles=R.uniform(.001,arc[-1]-.001,count)
        locations=np.searchsorted(arc,angles)
        np.add.at(p,locations,amount*R.choice([-1.,1.],count)*R.lognormal(0,spread,count))
    p=colour(p,214,3150,[(444,130,.76),(933,228,.68),(1717,455,.47)])
    p=unit(p)*motion
    body=unit(convolve(p,resonant(BOARD,.356,.00073))[:len(tt)])
    glaze=unit(convolve(p,resonant(BOWL,.226,.00053))[:len(tt)])
    ring=unit(granular(sec,137,2260,4520,[(408,114,.8),(1080,236,.39)],.68,.26))
    grain=unit(granular(sec,560,2920,1270,[(931,330,.84),(1440,317,.4)],.5))
    uneven=.83+.17*np.cos(arc*13)
    y=(.207*body+.262*glaze+.29*unit(p)+(.34*ring+.451*grain)*motion)*uneven
    y=colour(y,211,2900,[(449,111,.42),(781,196,.38),(1219,103,.14)])
    y=np.tanh(y/(4.43*rms(y)))
    add(y,.047,pulse(.062,236,2180,.011,.0028),.20)
    add(y,.853,pulse(.095,214,1130,.016,.0048),.088)
    return fade(y,.024,.036)

def lift():
    # Short peel of a damp foot ring, followed by a muted rim under the palm.
    # Avoid a second impact suggesting the cup is put down again.
    y=pad(.385)
    add(y,0.,finger(.104),.19)
    add(y,.008,pulse(.086,347,2120,.008,.0024),.25)
    add(y,.012,resonant(BOARD,.53,.0035),.116)
    add(y,.0128,resonant(BOWL,.64,.0011),.134)
    add(y,.018,pulse(.074,713,4080,.005,.0012),.075)
    add(y,.046,pulse(.235,345,1720,.021,.019),.026)
    return y

def create():
    y=pad(16.,True)
    ac.rooms.cache_clear()
    R.bit_generator.state=np.random.default_rng(280165).bit_generator.state
    ac.rooms('tea')
    def put(when,x,position,reflection,dB):
        stereo=stage(x,position,'tea',reflection)
        add(y,when,scale(stereo,lin(dB)))

    # Lightweight sleeve, overlapping folds brushing together during approach.
    advances=[(0,0),(.18,.15),(.29,.34),(.366,.25),(.525,.068),(.648,.14),
              (.8,.42),(.943,.77),(1.04,.51),(1.151,.23),(1.298,.39),
              (1.405,.82),(1.46,.64),(1.585,.19),(1.70,0)]
    put(1.,fabric(1.70,advances),(.55,.128),.117,-23.4)
    put(2.85,land(),.026,.129,-12.0)
    put(4.72,pivot(),.014,.107,-22.6)
    put(4.765,finger(.22),.122,.103,-30.7)
    put(5.362,finger(.29),.076,.108,-29.3)
    recedes=[(0,0),(.048,.19),(.133,.78),(.19,.85),(.30,.38),(.376,.17),
             (.445,.23),(.55,.44),(.655,.18),(.80,0)]
    put(6.2,fabric(.8,recedes,away=True),(.163,.54),.127,-25.8)
    catches=[(0,0),(.136,.08),(.216,.295),(.335,.82),(.41,.69),(.542,.91),
             (.67,.51),(.744,.49),(.803,.21),(.9,.029),(1,0)]
    put(7.9,fabric(1.,catches,wool=True),(-.525,-.214),.118,-23.7)
    put(12.10,lift(),(-.036,-.16),.092,-24.1)
    put(12.177,fabric(.343,[(0,0),(.061,.45),(.122,.74),(.221,.37),(.343,0)],
                       wool=True,away=True),(-.17,-.36),.13,-36.)
    return y

def measure(x):
    assert x.shape==(N,2) and np.isfinite(x).all()
    assert -12.12 < db(peak(x)) < -11.88
    for a,b in [(0.,1.),(3.91,4.72),(7.60,7.9),(9.5,12.1),(13.3,16.)]:
        assert np.count_nonzero(x[ns(a):ns(b)])==0,('noise in rest',a,b)
    print('cue      offset    peak    RMS     R/L   mono dB')
    for key,a,b,side in [('cotton',1.,2.7,1),('cup',2.85,3.25,0),('turn',4.72,5.68,0),
                         ('right',6.2,7.,1),('wool',7.9,8.9,-1),('lift',12.1,12.63,0)]:
        block=x[ns(a):ns(b)]
        balance=db(rms(block[:,1])/rms(block[:,0]))
        loss=db(rms(block.mean(axis=1))/rms(block))
        print(f'{key:8} {a:5.2f} {db(peak(block)):7.1f} {db(rms(block)):6.1f} {balance:6.2f} {loss:6.2f}')
        assert -42.<db(peak(block)) and loss>-2.0 and abs(np.mean(block))<.00015
        assert balance*side>1.0 if side else abs(balance)<1.1
    for a in (2.85,12.1):
        section=x[ns(a):ns(a+.021)]
        assert peak(section)>lin(-26),a
    assert rms(x[ns(1.04):ns(1.36)]) < rms(x[ns(2.23):ns(2.57)])

    def right_over_left(a,b):
        z=x[ns(a):ns(b)]
        return db(rms(z[:,1])/rms(z[:,0]))
    assert right_over_left(1.,1.6)>right_over_left(2.08,2.7)+1.5
    assert right_over_left(6.22,6.41)<right_over_left(6.54,6.81)-1.0
    assert peak(x[ns(12.1):ns(13.3)]) < .4*peak(x[ns(2.85):ns(3.25)])
    assert np.argmax(np.abs(x).max(axis=1)) in range(ns(2.85), ns(2.875))

def readback(path):
    with wave.open(str(path),'rb') as w:
        assert w.getparams()[:4]==(2,3,48000,768000)
        raw=w.readframes(N)
    assert len(raw)==6*N
    a=np.frombuffer(raw,'u1').reshape(-1,3).astype(np.int32)
    x=((a[:,0]<<8)|(a[:,1]<<16)|(a[:,2]<<24)).astype(np.float64).reshape(-1,2)/2**31
    print('PCM SHA-256',hashlib.sha256(raw).hexdigest())
    measure(x)

def save():
    x=create()
    assert np.all(np.isfinite(x)) and peak(x)<.3
    x[np.abs(x)<1.e-8]=0.
    dither=(R.random(x.shape)-R.random(x.shape))*(x!=0.)
    pcm=np.rint(x*(1<<23)+dither).astype('<i4')
    tmp=HERE/'tea.writing'
    with wave.open(str(tmp),'wb') as w:
        w.setparams((2,3,SR,N,'NONE','none'))
        w.writeframes(pcm.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    readback(tmp)
    tmp.replace(PATH)

if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        readback(PATH)
    elif not sys.argv[1:]:
        save()
    else:
        raise SystemExit('Use: python -B tea.py [--check]')
