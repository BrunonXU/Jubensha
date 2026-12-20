"""Seven-second alternative for the 51–58 s courtyard. Does not touch foley.wav."""
import foley as f
from foley import (ROOT, R, SR, U, TAU, add, colour, convolve, env, fade, granular,
                   lin, np, ns, pad, peak, rms, scale, smooth_noise, stage, t, mode_hit, wave)

def slip(sec, route, material, spacing, disorder, band):
    """Separate, uneven contact releases through the resonant body of a joint."""
    tt = t(sec)
    # Changes in normal pressure and surface grain. A small number of
    # longer dwells interrupt the quicker group of individual slips.
    speed = env(tt,route) * np.exp(.057*smooth_noise(len(tt),25) +
                                  .036*smooth_noise(len(tt),83))
    impulses = np.zeros(len(tt))
    at = 0.
    while int(at)<len(tt):
        n = int(at)
        impulses[n] = R.lognormal(0.,.25)
        dt = SR / speed[n]
        if n+int(dt*.125)<len(tt):
            impulses[n+int(dt*.125)] -= U(.13,.36)
        at += dt * R.lognormal(0.,disorder) * (U(1.16,1.58) if U()<spacing else 1.)
    response = mode_hit(.129,material,.00065,.022)
    z = convolve(impulses,response)[:len(tt)]
    z = colour(z,*band)
    z /= rms(z)+1e-12
    z = np.tanh(z/2.5)
    z *= np.clip(1+.21*smooth_noise(len(z),34)+.065*smooth_noise(len(z),101),.16,1.41)
    return scale(fade(z,.005,.015))


def rope_pass(i):
    sec=[.634,.565,.412][i]
    pull=slip(sec,[(0,20),(.10,38),(.24,58),(.31,64),(.42,39),(.6,14)],
        [(326,.47,.006),(481,.45,.004),(914,.67,.005),(1274,.5,.006),(1820,.32,.003)],
        .105,.25,(231,3420))
    strand=granular(sec,185,3100,2150,[(562,156,.83),(1130,245,.48),(1690,334,.23)])
    at=t(sec)
    norm=at/sec
    pressure=env(norm,[(0,0),(.15,.31),(.195,.6),(.26,.44),(.33,.31),(.437,.38),
                        (.52,.41),(.58,.95),(.64,.6),(.687,.49),(.73,.42),(.82,.28),(.91,.06),(1.,0)])
    if i==1:
        pressure=pressure[::-1]
    z=.245*pull+.42*strand
    f0=env(norm,[(0,442),(.16,506),(.34,496),(.61,534),(.73,510),(.89,422),(1.,372)])
    f0 *= (1+.035*smooth_noise(len(z),54))*[1.62,1.44,1.53][i]
    u=TAU*np.cumsum(f0)/SR
    note=.06*(np.sin(u)+.59*np.sin(2*u+.4)+.28*np.sin(3*u))
    a=np.clip(.52+smooth_noise(len(z),70)*.52,0,1)
    return (z+note*a)*pressure

if __name__=='__main__':
    y = pad(7.,True)
    for i, (at,gain) in enumerate([(.907,-19.75),(2.461,-22.5),(4.06,-26.3)]):
        sound=stage(rope_pass(i),-.27,'garden',.29)
        add(y,at,scale(sound,lin(gain)))
    assert y.shape==(336000,2) and .1<peak(y)<.11 and np.all(np.isfinite(y))
    q=np.rint(y*(1<<23)).astype('<i4')
    with wave.open(str(ROOT/'swing.wav'),'wb') as w:
        w.setparams((2,3,SR,len(y),'NONE','none'))
        w.writeframes(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes())
