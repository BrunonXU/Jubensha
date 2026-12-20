"""The last swing / 等雨停. Shared world-space geometry, motion and shots. Z up."""
from math import *
import random
import numpy as np
from pathlib import Path
DIR=Path(__file__).resolve().parent
R=random.Random(118)
U=R.uniform
import sys
sys.path.insert(0,str(DIR.parent/'studio'))
from animation.swing import V,PIVOT,CRANE,angle,swing,crane_at,closure
from cameras.sequence import camera
from materials.garden import iron,wood,dark,slate,stone,copper,lamp,amber,water
from lighting.garden_lights import LAMPS
from library.paper_crane import place
SCENE={}
def mesh(name,group,color,vertices,faces):
    k=(name,group,color)
    vs,fs=SCENE.setdefault(k,([],[]))
    off=len(vs); vs.extend(vertices)
    fs.extend(tuple(i+off for i in f) for f in faces)
def box(p,d,c,n="Station",g=0):
    a=V(p)+V(d)*V([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)])/2
    mesh(n,g,c,a,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def rod(a,b,r,c,n="Structure",g=0,s=10,ratio=1):
    a,b=V(a),V(b);v=b-a; v/=np.linalg.norm(v)
    i=np.cross(v,(0,1,0) if abs(v[1])<0.9 else (1,0,0));i/=np.linalg.norm(i)
    j=np.cross(v,i)
    th=np.arange(s)*tau/s
    pts=r*(np.cos(th)[:,None]*i+np.sin(th)[:,None]*j)
    mesh(n,g,c,np.vstack((a+pts,b+pts*ratio)),[(i,(i+1)%s,(i+1)%s+s,i+s) for i in range(s)]+[tuple(reversed(range(s))),tuple(range(s,s*2))])
box((0,6,-.052),(130,130,.1),water,'Rain garden')

for x in [-.99,2.39]:
    for y in [-1.02,1.02]:
        rod((x,y,-.1),(x,0,3.35),.063,iron)
        rod((x,y,-.1),(x,.917*y,.28),.079,slate)
        box((x,y,.015),(.31,.29,.105),stone,'Footings')
    rod((x,-.54,1.68),(x,.54,1.68),.037,iron)
rod((-1.17,0,3.35),(2.57,0,3.35),.085,iron,s=18)
for x in [.08,1.32]:
    rod((x-.08,0,3.35),(x+.08,0,3.35),.103,copper,s=18)
    rod((x,0,3.29),(x,0,.6),.014,dark,'Cord',1)
    for i in range(16):
        z=.54+i*.009
        rod((x,0,z),(x,0,z+.008),.024,copper,'Cord',1)
    for y in [-.175,.175]:
        rod((x,0,.63),(x,y,.365),.012,iron,'Cord',1)
    box((x,0,.394),(.074,.464,.048),iron,'Seat brackets',1)
for y in [-.16,0,.16]:
    box((.7,y,.454),(1.43,.15,.076),wood,'Cedar',1)
    for x in [.08,1.32]:rod((x,y,.49),(x,y,.496),.013,copper,'Screws',1)

place(mesh,CRANE,group=1)
def lightpost(x,y,h):
    rod((x,y,0),(x,y,h-.24),.042,iron)
    for z in (h-.25,h+.25):
        box((x,y,z),(.33,.33,.036),iron,"Lamps")
    rod((x,y,h+.262),(x,y,h+.415),.29,iron,'Lamps',s=4,ratio=.12)
    box((x,y,h),(.243,.243,.49),lamp,"Lamps")
    for i in [-.125,.125]:
        for j in [-.125,.125]:
            rod((x+i,y+j,h-.24),(x+i,y+j,h+.24),.012,iron,"Lamps")
for p in LAMPS:lightpost(*p)
for i in range(10):
    for j in range(3):
        box((-2.8+j*.505,1.29+i*.43,U(-.055,-.022)),(.493,.412,.19),stone,'Footpath')
for i in range(4):box((-2.2,5.55+i*.28,.056+.096*i),(2.9,.51,.165),stone,'Stairs')
box((-2.4,7.48,1.66),(6.75,1.95,3.33),dark)
box((-2.4,6.52,3.36),(7.46,2.81,.19),iron)
for j in range(3):box((-2.4,5.09+j*.095,3.40+j*.066),(7.56,.175,.066),slate)
for x in [-5.67,-3.23,-1.17,.83]:
    box((x,6.32,1.88),(.128,.216,2.92),wood)
    box((x,6.32,.4),(.22,.288,.83),stone)
for x in [-4.435,-.174]:
    box((x,6.482,1.83),(1.72,.03,1.74),(.86,.283,.093,.227),'Windows')
    for j in range(9): box((x-.86+j*.215,6.43,1.84),(.032,.064,1.84),dark)
    for j in range(6): box((x,6.42,.96+j*.348),(1.84,.064,.032),dark)
box((-2.2,6.455,1.62),(1.845,.06,2.48),amber,'Last train')
for x in [-3.61,-.79]:
    box((x,6.396,1.62),(1.76,.067,2.49),dark,"Sliding screen",2 if x< -2 else 3)
    for j in range(12):
        box((x-.827+.15*j,6.341,1.62),(.112,.061,2.43),wood,"Sliding screen",2 if x< -2 else 3)
    box((x+(.75 if x<-2 else -.75),6.275,1.52),(.038,.039,.265),copper,'Handle',2 if x<-2 else 3)
for i in range(160):
    x=U(-33,33);y=U(4,39)
    if y<9 and -7<x<2:continue
    h=U(6,15);r=U(.068,.436);bend=U(-1,1)
    rod((x,y,-.07),(x+bend,y,h),r,dark,'Grove',s=8,ratio=.24)
    for j in range(4):
        a=U(.18,.74); b=U(-2,2)
        rod((x+bend*a,y,h*a),(x+bend*a+b,y+.68,h*a+U(1,3)),r*.41,dark,'Grove',s=5,ratio=.06)
        if j==0 and y>9:
            box((x,y,U(.39,3.85)),(.052,.052,.097),R.choice([lamp,(.34,.76,1,3)]),'Distant lights')
for j in range(1200):
    x=U(-10,10); y=U(-3,9)
    if abs(x)<3.4 and y<3 or -4<x<-1 and y<6.5:continue
    h=U(.06,.86)
    for i in range(6):
        d=U(.02,.28);a=U(0,tau)
        mesh('Rushes',0,(.043,.082,.055,0),[(x-.017,y,0),(x+.025,y,0),(x+d*cos(a),y+d*sin(a),h*U(.45,1.1))],[(0,1,2)])
