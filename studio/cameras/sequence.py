"""Shot track. Returns camera point, target, lens, focus distance and aperture."""
import numpy as np
from animation.swing import V,crane_at

def camera(t):
    f=(t%4)/4
    if t<4:
        p=(-.83+f*.73,-5.86+f*.62,.69+.25*f); look=(.01,.6,1.32-.21*f);lens=37;d=5.9;ap=.009
    elif t<8:
        p=(2.07-.64*f,-1.495+.195*f,1.07-.285*f); look=crane_at(t)+(-.028,.018,.127);lens=68;d=np.linalg.norm(V(p)-crane_at(t));ap=.018
    elif t<12:
        p=(-1.7-f*.62,.73+.55*f,.43+.36*f);look=(-2.11,6.37,1.43);lens=31;d=5.61-f*.55;ap=.02
    else:
        p=(2.11+f*.7,-4.33-2.46*f,.94+.745*f);look=(.32,.55,1.18+.25*f);lens=40;d=4.71+2.6*f;ap=.011
    return V(p),V(look),lens,d,ap
