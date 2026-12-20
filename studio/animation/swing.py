"""World-space kinematics shared by the two renderers."""
from math import sin,cos,exp
import numpy as np
def V(values):
    return np.array(values,dtype=float)
PIVOT=V((.7,0,3.28))
CRANE=V((.94,-.027,.498))
def crane_at(t):return swing(CRANE,t)
def angle(t):return .191*sin(t*1.925-.59)*exp(-t*.084)
def swing(p,t):
    x,y,z=V(p)-PIVOT;a=angle(t)
    return PIVOT+(x,y*cos(a)-z*sin(a),z*cos(a)+y*sin(a))
def closure(t):
    f=min(max((t-8.72)/2.56,0),1);return .535*f*f*(3-2*f)
