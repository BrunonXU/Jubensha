"""World coordinates in metres (Z up). Each joinery board is an instance of one cube."""
from math import sin,cos,pi,sqrt
import random
import numpy as np
rng=random.Random(88481)
U=rng.uniform
V=lambda p:np.asarray(p,dtype=float)
# material ids: old cypress, dark frame, polished floor, plaster, glass, bronze,
# amber seam, patinated metal, black recess, rain glass, shoji, warm reveal
WOOD,FRAME,FLOOR,LIME,GLASS,BRASS,SEAM,IRON,VOID,FROST,PAPER,GLOW=range(12)
A, B, M, G, D = [],[],[],[],[]
DOOR=8.24
END=12.04
def add(center,extent,kind=WOOD,tone=1,group=0,exterior=False):
    (B if exterior else A).append([*center,*extent,float(kind),float(tone),U(0,211),float(group)])

def shell():
    # A denser joint at the edge of each full-width board catches the window.
    add((0,4,2.643),(3.02,18,.09),VOID)
    add((0,4,-.08),(2.62,17,.072),VOID)
    for i in range(14):
        x=-1.235+(i+.5)*.1765
        y=-4-U(0,2.31)
        while y<END:
            d=U(2.65,4.44)
            add((x,y+d*.5,-.019),(.1752,d-.0022,.038),FLOOR,U(.76,1.16))
            y+=d
        add((x,4,2.595),(.174,17,.047),WOOD,.52)
    for x in (-1.242,1.242):
        for z,w,h in [(.066,.12,.11),(.157,.084,.044),(2.268,.182,.135),(2.5,.125,.083)]:
            add((x,4,z),(w,17,h),FRAME)
    # Right wall: five independent, de-saturated sliding partitions and lime walls.
    add((1.322,4,1.3),(.083,17,2.66),VOID)
    for k in range(-2,6):
        y=.44+k*2.28
        add((0,y,2.455),(2.55,.137,.206),FRAME,.86)
        add((1.202,y,1.184),(.163,.157,2.36),FRAME,.98)
        add((1.217,y,.116),(.192,.191,.19),WOOD,.73)
        for h in [.28,2.18]:
            add((1.246,y+1.14,h),(.092,2.28,.072),WOOD,.8)
        add((1.257,y+1.14,2.38),(.07,2.28,.45),LIME,.5)
        for j in (0,1):
            yp=y+.57+1.14*j
            x=1.227-.021*j
            add((x+.032,yp,1.199),(.035,1.133,2.10),LIME if k%3!=0 else WOOD,.75)
            for edge in [-1,1]:
                add((x,yp+edge*.548,1.165),(.046,.046,2.172),FRAME,1.21)
            add((x,yp,.296),(.051,1.14,.465),WOOD,.8)
            for h in (.117,.541,2.146):
                add((x-.013,yp,h),(.053,1.132,.052),FRAME)
            add((x-.031,yp+(.436 if j==0 else -.436),.925),(.02,.069,.114),IRON)
            add((x-.041,yp+(.436 if j==0 else -.436),.925),(.01,.045,.087),VOID)
            if k in (-1,1,3,5):
                for c in range(1,7):
                    add((x-.021,yp-.54+c*.154,1.338),(.019,.016,1.585),WOOD,.8)
                for c in range(1,6):
                    add((x-.021,yp,.54+c*.266),(.02,1.09,.022),FRAME)
    # Two traditional transverse gateways give true foreground occlusion.
    for y,left,right in [(.52,-.659,.799),(5.02,-.793,.884)]:
        for side,x in [(-1,left),(1,right)]:
            w=1.25-abs(x)
            add((x,y,1.146),(.147,.16,2.30),FRAME,1.07)
            add((x,y,.103),(.175,.186,.204),WOOD,.73)
            add((x,y-.083,.183),(.18,.023,.04),IRON)
            add(((side*1.25+x)*.5,y,.232),(w,.065,.448),WOOD,.75)
            for h in (.482,1.867,2.155):
                add(((side*1.25+x)*.5,y,h),(w,.068,.044),FRAME,.87)
            for i in range(1,6):
                add((x+side*w*i/6,y,1.321),(.027,.04,1.694),FRAME,.83)
            add((x,y,2.096),(.23,.237,.115),WOOD,.805)
        add((0,y,2.24),(2.55,.182,.193),FRAME)
        add((0,y-.081,2.167),(2.55,.05,.03),WOOD)
        add((0,y,.013),(2.5,.127,.026),FRAME,1.03)
        for j in range(-8,9):add((j*.133,y,2.436),(.022,.059,.226),WOOD,.62)

def frame_panel(a,b,active=False,entry=False):
    # All components of a moving leaf, including glass and recessed pull, share one shift.
    width=b-a;c=(a+b)*.5; g=int(active)
    x=-1.148 if active else -1.252
    def piece(dx,dy,z,w,h,k,kind=WOOD,tone=1):
        add((x+dx,c+dy,z),(w,h,k),kind,tone,g)
    sill=.416 if entry else .292
    top=2.167
    h=top-sill
    for side in (-1,1):
        piece(0,side*(width/2-.045),1.123,.082,.09,2.206,FRAME,1.18)
        piece(.037,side*(width/2-.088),1.122,.016,.013,2.176,WOOD,1.02)
    piece(-.026,0,(top+sill)/2,.009,width-.119,h+.018,FROST if entry else GLASS)
    piece(-.014,0,sill/2,.038,width-.11,sill-.032,WOOD,.93)
    for n in range(1,5):
        piece(.010,(n/5-.5)*(width-.15),sill*.47,.017,.009,sill*.76,FRAME,.66)
    for z,w in [(.075,.10),(sill,.087),(top,.097)]:
        piece(.002,0,z,.086,width-.124,w,FRAME,1.29)
    for z in (sill+.044,sill-.047,top-.052):
        piece(.04,0,z,.017,width-.129,.013,WOOD)
    cnt=5 if entry else 4
    for i in range(1,cnt):
        piece(.016,(width-.156)*(i/cnt-.5),(top+sill)/2,.040,.018,h-.038,WOOD,.93)
    for k in range(1,6):
        piece(.014,0,sill+h*k/6,.037,width-.152,.022,FRAME,1.19)
    if entry:
        side=-1 if active else 1
        yy=side*(width/2-.0445)
        piece(.043,yy,.804,.006,.047,.194,BRASS,.85)
        piece(.0468,yy,.804,.004,.034,.159,VOID)
        piece(.049,yy+.012*side,.804,.005,.006,.144,BRASS,1.5)
        for z in (.717,.891,.157,sill-.014,1.984):
            piece(.049,yy,z,.005,.006,.006,BRASS,1.3)
        for d in (-1,1):
            piece(.043,d*(width/2-.044),.068,.009,.091,.088,IRON)
            for r in (-1,1):
                piece(.049,d*(width/2-.044)+r*.028,.069,.009,.009,.01,BRASS)
    if not active:
        add((-1.269,c,2.396),(.051,width,.288),LIME,.46)
    else:
        add((-1.269,c,2.396),(.051,width,.288),LIME,.46)

def glazing():
    limits=[-4,-2.9,-1.79,-.68,.43,1.54,2.65,3.76,4.87,5.98,7.07,DOOR,9.41,10.58,11.64,12.26]
    for a,b in zip(limits,limits[1:]):
        frame_panel(a,b,abs(a-DOOR)<.001, 7.06<a<10)
    for y in [-1.79,.43,2.65,4.87,7.07,10.58,11.96]:
        add((-1.188,y,1.165),(.198,.122,2.33),FRAME,.88)
        add((-1.188,y,.085),(.223,.151,.162),WOOD,.84)
    for x in [-1.146,-1.184,-1.235,-1.294]:
        add((x,(7.07+10.58)/2,.023),(.021,3.51,.045),WOOD,1.28)
    # Clear the rails and the opening; the inside jambs on either side remain.
    for i,obj in enumerate(A):
        if abs(obj[0]+1.242)<.001 and obj[1]==4 and obj[2]<.21:
            z=obj[2];obj[1]=1.41;obj[4]=11.21
            A.append([-1.242,11.38,z,obj[3],1.6,obj[5],*obj[6:]])
    add((-1.265,8.823,.002),(.32,3.45,.039),FRAME,.94)

def endwall():
    add((.0,END+.075,1.3),(3.2,.09,2.77),VOID)
    for s in (-1,1):
        x=s*.816+.026
        add((x,END-.05,1.08),(.115,.158,2.16),FRAME,.94)
        add((s*1.063+.026,END,1.08),(.42,.084,2.16),LIME,.74)
        add((s*1.063+.026,END-.033,.214),(.4,.075,.405),WOOD,1.04)
    for z in (2.11,2.46):
        add((.00,END-.07,z),(2.57,.157,.141),FRAME,.88)
    add((0,END,2.287),(2.55,.082,.282),PAPER,.35)
    for x in range(-10,11):
        add((x*.113,END-.095,2.29),(.023,.094,.29),WOOD,.89)
    for j in range(10):
        x=.026+(j-4.5)*.151
        add((x,END-.022,1.041),(.149,.054,2.033),WOOD,U(.68,1.05))
    for i in (-1,1):
        add((.026+i*.703,END-.063,1.046),(.083,.037,2.02),FRAME,.93)
    for z in (.066,.504,1.937):
        add((.026,END-.073,z),(1.423,.061,.069),FRAME,1.07)
    add((.026,END-.044,.012),(1.51,.018,.024),SEAM,1.1)
    add((.78,END-.062,.965),(.009,.01,1.88),GLOW,.50)
    add((-.447,END-.087,.981),(.053,.04,.223),IRON)
    add((-.443,END-.118,.986),(.023,.073,.038),BRASS,1.13)
    # The tiny delivery hatch, rim and a recessed catch, all closed.
    add((.084,END-.083,.226),(.558,.064,.299),VOID)
    add((.084,END-.121,.232),(.512,.029,.244),WOOD,1.48)
    for x in (-.181,.349):
        add((x,END-.135,.232),(.033,.027,.305),FRAME,1.14)
    for z in (.088,.381):
        add((.084,END-.139,z),(.546,.028,.031),WOOD,1.13)
    add((.084,END-.153,.292),(.123,.05,.018),BRASS,1.3)
    for x in (.034,.134):
        add((x,END-.138,.282),(.013,.055,.032),BRASS)
    add((.084,END-.126,.106),(.505,.012,.007),GLOW,.512)
    for x in (-.732,.781):
        for h in (.18,.85,1.81):
            add((x,END-.13,h),(.134,.016,.061),IRON,.78)
            for xi in [-.046,.042]:
                add((x+xi,END-.142,h),(.01,.012,.01),BRASS,.95)
    for x in [-.51,-.33,.15,.39,.59]:
        for h in [.519,1.934]:
            add((x,END-.107,h),(.011,.013,.011),IRON,1.36)

def tri(a,b,c,kind,s,anim=0):
    # Triangles for the courtyard canopy, split poles, ground and stonework.
    M.extend([[*a,kind,s,anim],[*b,kind,s,anim],[*c,kind,s,anim]])
def quad(a,b,c,d,kind,s,anim=0):
    tri(a,b,c,kind,s,anim);tri(a,c,d,kind,s,anim)
def pole(a,b,r,q,k=14,N=6):
    v=V(b)-V(a);v/=np.linalg.norm(v)
    u=np.cross(v,(1,0,0) if abs(v[0])<.81 else (0,1,0));u/=np.linalg.norm(u)
    w=np.cross(u,v);t=np.arange(N)*2*pi/N
    p=np.cos(t)[:,None]*u+np.sin(t)[:,None]*w
    a=V(a)+r*p;b=V(b)+q*p
    s=U(.72,1.13)
    for i in range(N):quad(a[i-1],b[i-1],b[i],a[i],k,s)
def leaves(origin,density,span=.53,l=1):
    center=V(origin)
    for i in range(density):
        a=U(0,6.283);dist=U(0,span)
        dx,dy=cos(a),sin(a)
        o=center+V((dx*dist,dy*dist,U(-.32,.37)*span))
        size=U(.073,.206)*l; w=U(.112,.226)*size
        blade=V((dx*size,dy*size,U(-.144,.097)*l))
        width=V((-dy*w,dx*w,U(-.8,.8)*w))
        mid=o+blade*.48+V((0,0,size*.176))
        s=U(.53,1.32)
        pt=o+blade*.218+V((0,0,size*.154))
        tip=o+blade*.724+V((0,0,size*.131))
        tri(o,pt-width*.61,pt+width*.61,15,s,1)
        quad(pt-width*.61,mid-width,mid+width,pt+width*.61,15,s,1)
        quad(mid-width,tip-width*.73,tip+width*.73,mid+width,15,s*.92,1)
        tri(o+blade,tip+width*.73,tip-width*.73,15,s*.84,1)
def yard():
    ext=lambda a,b,k,s=1:add(a,b,k,s,exterior=True)
    ext((-10,5,-.537),(19,50,.15),12)
    ext((-1.635,5,-.122),(.801,20,.192),13)
    ext((-2.262,8.842,-.282),(.675,1.58,.234),13)
    for i in range(19):
        ext((-1.716,i*1.13-4.5,2.32),(1.138,.061,.088),14,.84)
    ext((-1.671,5.5,2.445),(1.11,23,.177),14,.63)
    ext((-2.176,5.5,2.286),(.095,23,.139),14,.94)
    for i in range(54):
        x=U(-7.8,-2.4);y=U(-3,15.2);r=U(.12,.55)
        if i<8:x,y,r=-2.896-i*.63,8.81+sin(.94*i)*.39,U(.334,.441)
        N=10
        angs=np.arange(N)*pi*2/N
        h=-.371+U(-.039,.035)
        pts=[(x+r*U(.68,1.04)*cos(a),y+r*U(.74,1.26)*sin(a),h+U(-.018,.018)) for a in angs]
        for j in range(N):
            tri((x,y,h+.005),pts[j-1],pts[j],13,1.03)
            quad(pts[j-1],pts[j],(*pts[j][:2],-.563),(*pts[j-1][:2],-.563),13,.68)
    # Weathered garden wall, cap tiles. Grey sky leaks through distant bamboo.
    for j in range(19):
        y=j*1.47-5
        ext((-8.12,y,.43),(.107,1.47,1.826),16,U(.78,1.12))
        ext((-8.005,y-.73,.48),(.164,.171,1.917),14,.86)
        ext((-8.12,y,1.391),(.43,1.478,.163),13,.61)
        for c in range(7):ext((-8.07,y-.73+c*.212,1.477),(.48,.088,.046),13,.96)
    for j in range(49):
        x=U(-13,-8.53);y=U(-8,23)
        pole((x,y,-.54),(x+U(-.4,.4),y+U(-.49,.49),6),U(.035,.148),.027)
        leaves((x,y,U(2.13,5.31)),77,1.36,2.1)
    for x,y,r in [(-4.36,7.84,.14),(-5.32,10.3,.184),(-4.85,3.17,.171),(-5.9,1.12,.105),
                  (-4.5,5.69,.125),(-4.67,12.08,.178),(-4.9,-.28,.115)]:
        base=(x,y,-.506);tip=(x+U(-.19,.19),y+U(-.42,.42),1.536)
        pole(base,tip,r*1.17,r*.66,N=9)
        for j in range(7):
            branch=(tip[0]+U(-1.07,.95),tip[1]+U(-1.35,1.35),tip[2]+U(.536,2.651))
            pole(tip,branch,r*.45,.024)
            for k in range(4):
                twig=(branch[0]+U(-.8,.91),branch[1]+U(-.82,.91),branch[2]+U(-.57,.71))
                pole(branch,twig,.018,.003,N=4)
                leaves(twig,55,.663,1.11)
    for j in range(92):
        x=U(-7.73,-2.21);y=U(-3,14)
        if abs(y-8.96)<.62:continue
        z=U(-.30,.464)
        leaves((x,y,z),rng.randint(34,83),U(.371,.868),1.24)
        pole((x,y,-.53),(x-.09,y+.16,z),.022,.012,N=4)
    for j in range(29):
        x=U(-3.35,-2.43);y=U(9.64,10.68) if j%2 else U(6.7,7.98)
        h=U(.2,.812);pole((x,y,-.49),(x-.08,y+.041,h),.009,.006,N=4)
        leaves((x,y,h),24,.262,.8)
    for j in range(125):
        x=U(-6.31,-2.74);y=U(7.66,14.3)
        if abs(y-8.8)<.65:continue
        h=U(-.343,.21)
        leaves((x,y,h),31,.374,1.35)
    for j in range(13):
        x=U(-7.2,-4.1);y=U(10.41,13.62)
        if abs(y-11.02)<.76:continue
        for s in range(5):
            a=(x,y,-.473)
            b=(x+U(-.31,.38),y+U(-.42,.51),U(.66,2.44))
            pole(a,b,.015,.007,N=4)
            leaves(b,38,.317,.91)
    # Small timber downpipe at the edge of the porch.
    for y in [1.71,6.6,10.59]:
        pole((-2.15,y,-.52),(-2.15,y,2.339),.047,.047,17,10)
        for h in [.12,1.52]:pole((-2.15,y,h),(-2.15,y,h+.025),.057,.057,17,10)

def build():
    shell();glazing();endwall();yard()
    return np.asarray(A,'f4'),np.asarray(B,'f4'),np.asarray(M,'f4')
