"""MistRadio 102 s effects stem. Python + NumPy only, no inputs, no GPU.
Run 'python -B foley.py' to rebuild or append --check to audit the exported WAV.
Times refer to the printed picture timeline, sample zero = 00:00:00.
"""
import os
for flag in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[flag] = '1'
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import sys
import wave
import numpy as np

ROOT = Path(__file__).resolve().parent
WAV = ROOT / 'foley.wav'
SR = 48000
FRAMES = SR * 102
TAU = 2 * np.pi
R = np.random.default_rng(410875)
U = R.uniform

def ns(sec):
    return round(sec * SR)

def t(sec):
    return np.arange(ns(sec), dtype=np.float64) / SR

def pad(sec, stereo=False):
    return np.zeros((ns(sec), 2) if stereo else ns(sec), dtype=np.float64)

def peak(x):
    return float(np.max(np.abs(x)))

def rms(x):
    return float(np.sqrt(np.mean(x*x)))

def scale(x, a=1.):
    return x * (a / max(1e-15, peak(x)))

def db(a):
    return 20 * np.log10(max(a, 1e-12))

def lin(d):
    return 10**(d / 20)

def add(dest, sec, x, level=1.):
    i = ns(sec)
    n = min(len(x), len(dest)-i)
    assert i >= 0 and n > 0
    dest[i:i+n] += x[:n] * level

def ramp(times, seconds):
    return np.sin(np.minimum(times/seconds, 1.) * np.pi/2)**2

def fade(x, head=.0012, tail=.008):
    a, b = min(len(x), ns(head)), min(len(x), ns(tail))
    if a:
        x[:a] *= np.sin(np.linspace(0, np.pi/2, a))**2
    if b:
        x[-b:] *= np.cos(np.linspace(0, np.pi/2, b))**2
    return x

def env(times, points):
    p, v = zip(*points)
    return np.interp(times, p, v)

def smooth_noise(length, hz):
    # One control point per stochastic contact fluctuation.
    points = max(3, round(length / SR * hz))
    return np.interp(np.arange(length), np.linspace(0, length-1, points),
                     R.standard_normal(points))

def colour(x, lo, hi, modes=()):
    # Surface transfer: soft shoulders and individual material resonances.
    f = np.fft.rfftfreq(len(x), 1/SR)
    gain = np.sqrt(1 / ((1 + (lo/np.maximum(f,.001))**6) * (1 + (f/hi)**6)))
    if modes:
        shape = np.ones(len(f)) * .22
        for centre, width, amp in modes:
            shape += amp / np.sqrt(1 + ((f-centre)/width)**2)
        gain *= shape
    return np.fft.irfft(np.fft.rfft(x) * gain, n=len(x))

def air(sec, lo, hi, modes=()):
    x = colour(R.standard_normal(ns(sec)), lo, hi, modes)
    return x / (rms(x) + 1e-12)

def convolve(a, b):
    n = len(a) + len(b) - 1
    size = 1 << (n-1).bit_length()
    return np.fft.irfft(np.fft.rfft(a,size)*np.fft.rfft(b,size), size)[:n]

def mode_hit(sec, modes, attack=.002, variation=.025):
    # (frequency, level, decay time constant), with a different contact point per take.
    tt = t(sec)
    x = np.zeros_like(tt)
    for f, level, tau in modes:
        w = TAU * f * U(1-variation,1+variation)
        n = min(len(tt), ns(tau*8))
        a = tt[:n]
        x[:n] += U(.8,1.12)*level*np.sin(w*a+U(-.6,.6)) * np.exp(-a/tau)
    return scale(fade(x,attack,.008))

def pulse(sec, lo, hi, tau, attack=.0014, modes=()):
    return scale(fade(air(sec,lo,hi,modes)*np.exp(-t(sec)/tau),attack))

def wood(pitch=1., weight=1., softness=1.):
    # Low bending modes from the board and an irregular, much shorter contact.
    dur = .42
    bank = [(87, .35, .060), (134, .82, .044), (191, .52, .036),
            (275, .36, .027), (389, .27, .021), (543, .14, .015),
            (739, .08, .014), (1187, .073, .01)]
    modes = [(f*pitch, a, decay*weight) for f,a,decay in bank]
    x = mode_hit(dur, modes, .0032*softness, .07)
    x += .94 * pulse(dur, 63*pitch, 540*pitch/softness**.55, .032*weight,.0037*softness)
    x += .32 * pulse(dur, 400, 2800/softness**.8, .012*weight,.0015*softness)
    return scale(x)

def granular(sec, lo, hi, density, modes=(), lump=1., scatter=.18):
    # Superpose individual asperities and the continuous fibre/skin noise.
    n = ns(sec)
    y = np.zeros(n)
    k = int(sec*density)
    np.add.at(y, R.integers(n, size=k), R.standard_normal(k)*R.lognormal(0,.45,k))
    y = colour(y,lo,hi,modes)
    y /= rms(y) + 1e-12
    y += scatter*air(sec,lo,hi,modes)
    y *= np.clip(1 + lump*(.28*smooth_noise(n,28)+.22*smooth_noise(n,135)),.18,2.)
    return scale(fade(y))

def rasp(sec, rate, lo, hi, modes, tone=.45, jitter=.14):
    # Friction alternates between sticking and slipping. The uneven impulse train
    # excites the same piece of material as the broad scrape.
    tt = t(sec)
    velocity = env(tt, rate) * np.clip(1 + .08*smooth_noise(len(tt),20)
                                         + jitter*smooth_noise(len(tt),160),.37,1.7)
    hits = np.flatnonzero(np.diff(np.floor(np.cumsum(velocity)/SR)))
    z = np.zeros(len(tt))
    z[hits] = R.lognormal(0,.31,len(hits))
    z = colour(z,lo,hi,modes)
    z /= rms(z) + 1e-12
    z = tone*z + (1-tone)*air(sec,lo,hi,modes)
    z *= np.clip(1+.38*smooth_noise(len(z),24)+.17*smooth_noise(len(z),95),.05,2)
    # A few knots catch much harder than neighbouring fibres. Smoothly round
    # their peaks, as the contacting surfaces give, without limiting the stem.
    z = np.tanh(z / (3.1*rms(z)+1e-12))
    return scale(fade(z,.012,.033))

# Decay, diffuse onset and the first few reflections (ms, position, level).
# The first and the final book share one room fingerprint.
SPACES = {
 'tavern':(.91,.029,[(6,-.71,.44),(10,.7,.36),(16,-.35,.28),(23,.86,.21),(33,-.69,.15)]),
 'gallery':(1.47,.039,[(5.1,-.8,.38),(10,.55,.31),(15.5,-.66,.23),(27,.5,.27),
                         (41,-.31,.19),(57,.35,.15),(85,-.26,.11)]),
 'veranda':(.73,.042,[(4,.2,.46),(13,-.6,.29),(23,.8,.17),(51,-.7,.11)]),
 'garden':(1.65,.102,[(29,.73,.48),(47,-.88,.22),(78,.5,.25),(113,-.1,.1)]),
 'valley':(3.7,.147,[(39,-.6,.42),(84,.62,.45),(139,-.83,.23),(201,.92,.18),
                       (267,-.63,.14),(356,.57,.095),(445,-.9,.069)]),
 'entry':(.77,.025,[(4,.64,.44),(11,-.72,.37),(21,.63,.19),(35,-.45,.12)]),
 'tea':(.60,.018,[(3.6,-.36,.45),(8,.6,.35),(12.7,-.8,.25),(19,.7,.18)])}

@lru_cache(None)
def rooms(name):
    decay, pre, taps = SPACES[name]
    tt = t(decay)
    ir = pad(decay,True)
    diffuse = np.maximum(0.,tt-pre)
    # Late diffusion decays faster at high frequencies. Only the far low tail
    # is shared between ears. No noise floor is added to the stem.
    for lo,hi,life,amp in [(56,380,1.,.28),(330,1850,.79,.46),(1500,5900,.45,.16)]:
        shape = (tt>pre) * ramp(diffuse,.032) * np.exp(-6.91*diffuse/(life*decay))
        shared = air(decay,lo,hi)
        for ear in (0,1):
            match = .76 if hi < 400 else .32
            x = (match*shared+np.sqrt(1-match**2)*air(decay,lo,hi))*shape
            ir[:,ear] += x*(amp / (np.linalg.norm(x)+1e-12))
    for delay, pan, amp in taps:
        for ear, side in enumerate((-1,1)):
            i = ns(delay*.001 - side*pan*.0003)
            chip = np.exp(-np.arange(24)/U(1.4,3.1))
            ir[i:i+24,ear] += chip/chip.sum()*amp*(1+.42*pan*side)
    return ir

def stage(x, pan, space, wet):
    # Equal-power panorama, a sub-millisecond propagation difference, then room return.
    # Remove drift from asymmetrical stick/slip forces below 31 Hz. Pad to
    # prevent the far end of a cue from folding into the attack.
    n = ns(.094)
    x = colour(np.pad(x,n),31,16900)[n:-n]
    x = fade(x,.0004,.012)
    if isinstance(pan,tuple):
        p = env(np.arange(len(x))/len(x),[(0,pan[0]),(.19,pan[0]),(.8,pan[1]),(1,pan[1])])
        centre = (pan[0]+pan[1])/2
    else:
        p = centre = pan
    ir = rooms(space)
    spread = np.stack([convolve(x,ir[:,ear]) for ear in (0,1)],axis=1)
    spread *= wet*np.linalg.norm(x)/(np.linalg.norm(spread)+1e-12)
    for ear, side in enumerate((-1,1)):
        # Narrow stereo pair. Retain the attack of the 1.5-2.2 kHz droplets
        # when both channels are summed into one loudspeaker.
        delay = ns(.00023*max(0,-side*centre))
        spread[delay:delay+len(x),ear] += x * np.sqrt(.5 + .5*side*p)
    return spread

def hinge():
    y = pad(1.19)
    add(y,0,wood(1.34,.72,1.6),.35)
    add(y,.043,wood(.81,.91,1.31),.23)
    sec = .84
    path = [(0,55),(.15,103),(.29,150),(.37,159),(.57,112),(.66,82),(.84,38)]
    pull = rasp(sec,path,108,2210,[(247,30,.62),(437,21,1.3),(858,40,.76),
                                   (1241,64,.44)],.66,.105)
    shape = env(t(sec),[(0,0),(.12,.5),(.2,.38),(.32,1),(.44,.64),(.49,.14),
                         (.58,.49),(.69,.32),(.84,0)])
    drag = granular(sec,75,560,1150,[(125,25,1),(254,53,.51)])
    add(y,.047,scale((pull+.53*drag)*shape),.75)
    add(y,.818,wood(.82,1.1,1.65),.23)
    return y

def chair():
    y = pad(.91)
    for start, duration, pan in [(0,.34,1),(.086,.33,.54)]:
        body = rasp(duration,[(0,35),(.08,72),(.143,107),(.23,56),(.34,33)],54,1050,
                    [(114,28,1),(208,33,.64),(382,26,.56),(715,76,.22)],.59,.28)
        skin = granular(duration,320,2350,1570,[(512,172,.82),(1410,350,.28)])
        force = env(t(duration),[(0,0),(.053,.61),(.12,.92),(.17,.29),(.24,.6),(.34,0)])
        add(y,start,(body+skin*.32)*force,pan)
    add(y,.314,wood(.89,.84,1.38),.62)
    add(y,.398,wood(1.02,.78,1.73),.27)
    return y

def sheet():
    # Finger pad, lifted paper, bending edge, then a thin bundle landing.
    y = pad(1.05)
    sec = .92
    tt = t(sec)
    body = granular(sec,190,3350,4950,[(387,85,.72),(779,197,1.1),(1280,180,.79)])
    edge = granular(sec,1050,10400,13220,[(2150,470,.78),(4640,900,.6)])
    moving = env(tt,[(0,0),(.065,.23),(.12,.1),(.173,.06),(.243,.33),(.285,.21),
                      (.384,.8),(.42,1),(.471,.36),(.513,.13),(.58,.52),(.641,.44),
                      (.699,.16),(.745,.18),(.81,.26),(.92,0)])
    add(y,0,(body*.92+edge*.88)*moving)
    for at, strength in [(.09,.13),(.191,.21),(.268,.28),(.338,.18),(.403,.32),
                         (.478,.25),(.560,.56),(.58,.23),(.635,.22),(.768,.11)]:
        flake = pulse(.088,U(470,1330),U(4900,9600),U(.006,.014),.00058)
        add(y,at,flake,strength)
    add(y,.238,wood(2.81,.33,1.22),.12)
    add(y,.404,pulse(.21,205,1170,.041,.009),.53)
    add(y,.571,pulse(.26,186,2050,.044,.004),.64)
    add(y,.587,wood(1.41,.71,1.38),.29)
    return y

def step(i):
    y = pad(.83)
    timing = [.098,.127,.095,.141][i]
    offset = [1,1.09,.97,.93][i]
    # A thin sole lands heel first. Toe contact and the board flex follow.
    add(y,0,wood(.79*offset,1.07,1.86),.83)
    add(y,.021,wood(1.12*offset,.66,1.58),.34)
    add(y,timing,wood(.98*offset,.91,1.43),.57)
    add(y,timing+.03,pulse(.22,86,1110,.048,.009),.29)
    tt = t(.355)
    contact = env(tt,[(0,0),(.038,.43),(.087,.24),(.147,1),(.174,.76),(.235,.32),(.355,0)])
    sole = granular(.355,185,2480,2770,[(290,122,1),(740,200,.5),(1310,320,.37)])
    add(y,.012,scale(contact*sole),.44)
    if i == 2:
        twist = rasp(.33,[(0,47),(.15,87),(.22,74),(.33,33)],145,1130,
                     [(321,21,1),(577,44,.4)],.61,.17)
        add(y,.162,twist*np.sin(np.pi*t(.33)/.33)**1.1,.27)
    if i!=3:
        add(y,.38,pulse(.32,310,2250,.061,.025),.11)
    return y

def hatch():
    y = pad(.85)
    drag = granular(.19,200,1290,890,[(239,28,1),(513,70,.5)])
    add(y,0,drag*np.sin(t(.19)*np.pi/.19),.36)
    add(y,.163,wood(1.64,.77,1.16),.82)
    add(y,.198,wood(1.26,.88,1.54),.33)
    add(y,.313,wood(2.39,.46,1.28),.13)
    return y

def glass(voices):
    # Each separate shard keeps its own modal signature through the bounces.
    # A jagged edge and a stem on wet wood, with no crash sample.
    out = pad(1.53,True)
    for fund,pan,level,tl in voices:
        shape = [(fund,1.,.049),(fund*1.036,.31,.036),(fund*1.53,.45,.025),
                 (fund*2.32,.27,.019),(fund*3.24,.14,.011)]
        shape = [(f,a,k*(1850/fund)**.64) for f,a,k in shape if f<10000]
        piece = pad(1.42)
        for at, amp in tl:
            resonating = mode_hit(.31,shape,.00085,.0015)
            grit = pulse(.082,1140,6900,.008,.0009)
            add(piece,at,resonating,amp*.81)
            add(piece,at,grit,amp*.67)
            add(piece,at,wood(2.45,.42,1.13),amp*.39)
        p = np.array([np.sqrt(.5-pan*.5),np.sqrt(.5+pan*.5)])
        out[:len(piece)] += piece[:,None]*p*level
    add(out,0.,wood(1.04,.73,1.23)[:,None]*np.array([.74,.58]),.76)
    add(out,.056,pulse(.17,1800,8000,.036,.003)[:,None]*np.array([.71,.62]),.35)
    return out

def bonsho():
    # Bronze shell. Slightly split modes give beating without vibrato.
    # High bronze fades quickly, the low undulation continues under the plaque.
    dur = 8.27
    tt = t(dur)
    tones = np.zeros(len(tt))
    modes = [
        # Hz, modal gain, 1/e s, bloom s, paired-mode split Hz, paired weight
        (84.18, 1.0, 2.16, .153, .514, .47),
        (173.64,.54, 1.47, .083, .883, .48),
        (204.50,.196,1.08, .052,1.46, .5),
        (323.15,.295,1.25, .087,1.12, .30),
        (447.6, .23, .72, .048,1.96, .56),
        (539.1, .117,.46, .052,2.44, .48),
        (659.4, .105,.83, .058,2.79, .45),
        (858.97,.113,.62, .036,3.37, .50),
        (1041.2,.063,.48,.047,4.13,.57),
        (1297.1,.048,.30,.032,4.71,.25),
        (1560.4,.042,.21,.024,5.45,.18),
        (1944.7,.037,.18,.017,9.18,.33),
        (2320.2,.02, .15,.012,9.98,.41)]
    for f,amp,tau,bloom,split,w in modes:
        n = min(ns(tau*8.0),len(tt))
        ti = tt[:n]
        phase = U(-np.pi,np.pi)
        first = np.sin(TAU*f*ti+phase)
        other = np.sin(TAU*(f+split)*ti+phase+U(-1.55,1.55))
        tones[:n] += amp*(first+w*other)*np.exp(-ti/tau)*ramp(ti,bloom)
    # First contact is resolved through the bell wall, never a bare hammer click.
    y = scale(tones)
    add(y,0.,wood(.76,1.46,2.2),.34)
    add(y,.005,pulse(.81,77,840,.077,.011),.29)
    add(y,.007,pulse(.61,570,2710,.048,.009),.072)
    add(y,.025,pulse(1.75,76,380,.21,.076),.085)
    return fade(y,.006,.97)

def swing(i):
    # Fibre grip loosening in a branch notch, not a metal playground squeal.
    sec = [.62,.54,.43][i]
    bend = [(0,53),(.12,86),(.19,98),(.32,74),(.47,52),(.62,34)]
    if i==1:
        bend = [(0,42),(.16,68),(.26,101),(.33,83),(.54,48)]
    grip = rasp(sec,bend,132,1740,[(244,20,.65),(397,18,1.),(662,33,.37),
                                    (963,39,.25)],.66,.146)
    fibre = granular(sec,370,3760,1450,[(775,205,.68),(1570,350,.42)])
    x = (grip+.38*fibre) * np.sin(np.pi*t(sec)/sec)**1.56
    add(x,.092,pulse(.17,176,885,.027,.007),.117)
    return x

def slider():
    y = pad(1.49)
    sec = .94
    tt = t(sec)
    force = env(tt,[(0,0),(.067,.23),(.15,.42),(.31,.92),(.47,.85),(.57,1),
                    (.76,.69),(.87,.42),(.94,0)])
    track = [(0,15),(.15,56),(.39,113),(.61,103),(.76,76),(.94,22)]
    lower = rasp(sec,track,57,980,[(119,27,.83),(178,23,1),(325,47,.54),
                                   (520,57,.26)],.51,.35)
    upper = granular(sec,131,3570,4900,[(459,112,.92),(1200,293,.51)])
    add(y,0,wood(.93,.89,1.22),.29)
    add(y,.036,scale(force*(lower+.54*upper)),.93)
    for at,amp in [(.133,.12),(.246,.137),(.31,.106),(.352,.095),(.396,.151),
                   (.44,.112),(.50,.094),(.561,.125),(.655,.112),(.804,.098)]:
        add(y,at,wood(1.59,.5,1.08),amp)
    add(y,.937,wood(.89,1.21,1.34),.72)
    add(y,.961,wood(1.29,.89,1.48),.3)
    add(y,1.037,wood(1.07,.67,1.46),.13)
    return y

def drip(freq):
    # Milliseconds of bubble response and a much softer splash on the wet sill.
    tt = t(.14)
    phase = TAU*freq*(tt+.92*tt*tt)
    y = pad(.34)
    add(y,0,pulse(.095,920,7150,.0053,.00087),.39)
    add(y,.0013,pulse(.10,580,2410,.012,.0013),.38)
    add(y,.0028,fade(np.sin(phase)*np.exp(-tt/.0052),.00088,.024),.69)
    add(y,.0083,pulse(.10,1450,6000,.005,.001),.15)
    add(y,0,wood(3.1,.38,1),.23)
    return y

def teacup():
    # A single cup, body still held at the rim. The foot meets the table in two
    # contacts, sits down flat, then glides very slightly under the fingertips.
    y = pad(.99)
    resonances = [(1107,.92,.042),(1172,.38,.027),(2220,.54,.033),
                  (3121,.28,.018),(4818,.12,.011),(5341,.09,.009)]
    add(y,0,wood(1.16,.74,1.23),.94)
    add(y,.0006,mode_hit(.25,resonances,.001,.0008),.51)
    add(y,.002,pulse(.12,645,5590,.0073,.0013),.41)
    add(y,.018,mode_hit(.28,resonances,.0017,.0009),.38)
    add(y,.022,wood(1.59,.64,1.21),.41)
    add(y,.041,pulse(.11,220,3100,.012,.0018),.12)
    sec = .265
    base = granular(sec,240,2800,3350,[(485,89,.78),(1250,160,.64)])
    add(y,.177,base*(np.sin(np.pi*t(sec)/sec)**1.2),.27)
    add(y,.405,wood(1.24,.63,1.5),.113)
    return y

def close_book():
    y = pad(1.24)
    sec = .63
    tt = t(sec)
    sh = env(tt,[(0,0),(.061,.45),(.136,.89),(.158,1),(.185,.42),(.201,.12),
                 (.24,.19),(.312,.23),(.40,.11),(.55,.17),(.63,0)])
    pages = granular(sec,450,5760,7690,[(731,148,.81),(1514,435,.78),(2811,450,.41)])
    add(y,0,scale(pages*sh),.45)
    for at, strength in [(.037,.064),(.086,.081),(.123,.125),(.14,.15),(.145,.23),
                         (.157,.27),(.162,.315),(.169,.24),(.18,.22),(.267,.081),(.418,.048)]:
        add(y,at,pulse(.093,713,5340,.0072,.0016),strength)
    add(y,.113,pulse(.34,66,771,.052,.035),.41)
    add(y,.17,wood(.83,1.28,1.62),.94)
    add(y,.176,pulse(.42,100,1700,.035,.0037),.56)
    add(y,.187,wood(1.13,.93,1.53),.38)
    add(y,.238,wood(.98,.82,1.51),.14)
    return y

def print_stem():
    stem = np.zeros((FRAMES,2), np.float64)

    def put(at,x,pan,room,wet,level,clip=None):
        if x.ndim == 2:
            centre = x.mean(axis=1)
            y = stage(centre*np.sqrt(2),pan,room,wet)
            y[:len(x)] += x-centre[:,None]
        else:
            y = stage(x,pan,room,wet)
        if clip:
            y = y[:ns(clip)]
            y[-ns(.86):] *= np.cos(np.linspace(0,np.pi/2,ns(.86)))[:,None]**2
        add(stem,at,scale(y,lin(level)))

    put(7.600,hinge(),(-.27,-.105),'tavern',.34,-17.8)
    put(10.500,chair(),.283,'tavern',.31,-18.9)
    put(13.800,sheet(),(.185,-.159),'tavern',.177,-14.7)
    for k,(when,pan,level) in enumerate([(20.159,-.112,-16.6),(21.106,.065,-17.9),
                                        (22.104,.027,-19.1),(23.322,.177,-21.8)]):
        put(when,step(k),pan,'gallery',.39+.086*k,level)
    put(25.509,hatch(),.234,'gallery',.275,-20.4)
    fragments = glass([
        (1511,-.31, .91,[(.002,1),(.152,.43),(.218,.25),(.267,.12)]),
        (2276,-.11, .73,[(.029,.88),(.076,.72),(.109,.28)]),
        (1894, .08, .6,[(.075,.95),(.278,.48),(.411,.29),(.49,.19),(.54,.11)]),
        (3413,-.21, .39,[(.094,.82),(.181,.6),(.238,.4),(.273,.21)]),
        (3027, .26, .39,[(.125,.83),(.37,.66),(.52,.45),(.625,.36),(.697,.2)]),
        (4051,-.56, .31,[(.168,.83),(.261,.49),(.326,.39)]),
        (2591,-.23, .27,[(.592,.71),(.92,.47),(1.007,.25)])])
    put(28.950,fragments,-.037,'veranda',.27,-16.2)
    put(33.400,bonsho(),-.105,'valley',.44,-15.45,8.19)
    for k,(when,level) in enumerate([(51.907,-19.75),(53.461,-22.5),(55.06,-26.3)]):
        put(when,swing(k),-.345+.034*k,'garden',.40,level)
    put(64.900,slider(),(.13,-.198),'entry',.313,-16.4)
    for when,pitch,pan,level in [(66.636,1742,.362,-22.8),(67.083,2207,.38,-29.1),
                                 (68.49,1499,.446,-23.54),(70.31,1934,.378,-27.64)]:
        put(when,drip(pitch),pan,'entry',.239,level)
    put(72.600,teacup(),-.015,'tea',.168,-13.4)
    put(95.800,close_book(),.01,'tavern',.365,-8.)
    return stem

def save(y):
    # TPDF at 24 bits, gated to preserve *exact* silence between effects.
    assert y.shape == (FRAMES,2) and np.all(np.isfinite(y)) and peak(y)<.42
    temp = ROOT/'foley.writing'
    with wave.open(str(temp),'wb') as w:
        w.setparams((2,3,SR,FRAMES,'NONE','not compressed'))
        for i in range(0,len(y),SR):
            a = y[i:i+SR].copy()
            a[np.abs(a)<1e-8] = 0.
            s = (R.random(a.shape)-R.random(a.shape))*(a!=0.)
            q = np.rint(a*(1<<23)+s).astype('<i4')
            w.writeframesraw(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
    return temp

CUES = [
 ('hinge',7.6,9.9),('chair',10.5,12.9),('page',13.8,16),
 ('footsteps',20.159,25.509),('hatch',25.509,28.95),('shards',28.95,32),
 ('bell',33.4,41.59),('swing',51.907,57.9),('slider',64.9,66.636),
 ('umbrella',66.636,71.9),('teacup',72.6,75),('book',95.8,99)]
QUIET = [(0,7.6),(16,20.159),(32,33.4),(41.59,51.907),(57.9,64.9),
         (75,95.8),(99,102)]

def audit(file):
    with wave.open(str(file),'rb') as w:
        assert w.getparams()[:4] == (2,3,SR,FRAMES)
        raw = w.readframes(FRAMES)
    assert len(raw) == FRAMES*6
    a = np.frombuffer(raw,np.uint8).reshape(-1,3).astype(np.int32)
    y = ((a[:,0]<<8) | (a[:,1]<<16) | (a[:,2]<<24)).astype(np.float64).reshape(-1,2)/2**31
    del a
    for start,end in QUIET:
        assert not y[ns(start):ns(end)].any(),(start,end)
    assert abs(db(peak(y))+8)<.011
    assert np.sum(np.abs(y[0]))==np.sum(np.abs(y[-1]))==0.
    data = dict(duration_s=102,frames=FRAMES,sample_rate=SR,channels=2,pcm_bits=24,
                peak_dBFS=round(db(peak(y)),3),hash_pcm=hashlib.sha256(raw).hexdigest(),
                silent_windows_s=QUIET,cues=[])
    del raw
    print('Cue             At     Peak  50ms RMS   400ms    Mono loss')
    for name,at,to in CUES:
        x = y[ns(at):ns(to)]
        assert np.max(np.abs(x[:ns(.1)]))>lin(-65),name
        mono = x.mean(axis=1)
        def loudest(window):
            size = ns(window)
            p = np.sum(x*x,axis=1).cumsum()
            return round(db(np.sqrt(np.max(p[size:]-p[:-size])/(2*size))),2)
        row = dict(name=name,offset_s=at,peak_dBFS=round(db(peak(x)),2),
                   max_rms50ms=loudest(.05),max_rms400ms=loudest(.4),
                   mono_change_dB=round(db(rms(mono)/rms(x)),2))
        assert row['mono_change_dB']>-3.2 and abs(x.mean())<.0001,name
        print(f"{name:12} {at:7.3f} {row['peak_dBFS']:7.2f} {row['max_rms50ms']:8.2f} {row['max_rms400ms']:8.2f} {row['mono_change_dB']:9.2f}")
        data['cues'].append(row)
    print('Bell decay, dBFS RMS seconds 0-7:',[round(db(rms(z)),1) for z in np.split(y[ns(33.4):ns(41.4)],8)])
    return data

if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        audit(WAV)
    elif not sys.argv[1:]:
        work = save(print_stem())
        report = audit(work)
        work.replace(WAV)
        (ROOT/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    else:
        raise SystemExit('usage: python -B foley.py [--check]')
