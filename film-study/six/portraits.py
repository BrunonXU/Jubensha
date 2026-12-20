"""An original chamber piece. Six anonymous cast-paper faces, a low camera and one turning sheet."""
import sys,math
from pathlib import Path
import numpy as np
from math import sin,cos,pi,exp,sqrt
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'nocturne'))
import setpiece as S
from setpiece import norm,e,mix,box,tube,quad,lathe,stage,add
colors=S.colors+['c4bca8','534439','2d201b','caad76','8c2017','4b120c','271c19','f1ddbe','beb59d']
S.group={k:q for k,q in S.group.items() if k in ('bones','light','chair','supper','paper','binding')}
group=S.group
# Left-hand manuscript on the open book.
stage('inscription')
quad(36,(-.235,-.156,0.),(-.003,-.156,0.),(-.003,.156,0.),(-.235,.156,0.))
def g(x,s):
    return np.exp(-(x/s)**2)
def shape(x,h):
    a=np.abs(x)
    cheek= .0062*g(a-.044,.019)*g(h-.093,.021)
    hollow=-.0104*g(a-.032,.024)*g(h-.114,.014)
    brow=.007*g(a-.031,.021)*g(h-.132,.008)+.002*g(x,.034)*g(h-.145,.012)
    eye=.0048*g(a-.031,.014)*g(h-.110,.0064)
    bridge=.0137*g(x,.0099)*g(h-.098,.028)+.006*g(x,.014)*g(h-.086,.017)
    nose=.0207*g(x,.011)*g(h-.080,.009)+.0093*g(a-.0105,.0058)*g(h-.075,.006)
    nost=-.0039*g(a-.008,.0035)*g(h-.0735,.0024)
    bow=h-(.047+.0018*g(a-.005,.004)-.0019*g(a-.022,.006))
    lips=g(x,.019)*(.0046*g(bow-.0028,.0034)+.0051*g(bow+.0046,.0045)-.003*g(bow,.001))
    chin=.0051*g(x,.025)*g(h-.018,.012)
    mou=.003*g(x,.021)*g(h-.056,.009)-.0011*g(x,.002)*g(h-.063,.007)
    return brow+cheek+eye+hollow+bridge+nose+nost+lips+chin+mou
def xyz(u,v):
    # Horizontal cross sections, in metres. U=0 is the tip of the nose.
    ztab=[0,.004,.011,.025,.042,.063,.084,.107,.124,.143,.165,.186,.202,.215,.224,.231,.234]
    width=np.interp(v,ztab,[.003,.019,.032,.047,.055,.062,.070,.070,.071,.074,.076,.073,.066,.057,.043,.024,.001])
    front=np.interp(v,ztab,[.068,.075,.080,.081,.081,.079,.078,.074,.080,.082,.080,.074,.065,.053,.038,.017,-.006])
    rear=np.interp(v,ztab,[-.066,-.046,-.009,.033,.060,.077,.088,.095,.098,.098,.094,.086,.076,.066,.051,.037,.010])
    if np.ndim(v)==2 and len(v)>100:
        for ring in (width,front,rear):
            for j in range(7):
                ring[1:-1]=(ring[2:]+2.*ring[1:-1]+ring[:-2])*.25
    x=width*np.sin(u)
    y=(rear-front)*.5-(rear+front)*.5*np.cos(u)
    y-=np.maximum(0,np.cos(u))**2*(shape(x,v)+.008*g(np.abs(x)-.049,.019)*g(v-.099,.074))
    return np.stack([x,y,v],axis=-1)
def sheet(name,m,p,uv):
    h,w=p.shape[:2]
    faces=[]
    for j in range(1,h):
        for i in range(1,w):
            a=j*w+i;faces.append((a-w-1,a-w,a,a-1))
    add(m,p.reshape(-1,3),faces,uv.reshape(-1,2),True)
def curve(line,thickness,mat,seg=5):
    pts=[];fc=[]
    for j,v in enumerate(line):
        normal=norm(line[min(j+1,len(line)-1)]-line[max(j-1,0)])
        tangent=norm(np.cross(normal,[0,1,0]));b=norm(np.cross(normal,tangent))
        for i in range(seg):
            a=i*2*pi/seg
            pts.append(v+thickness*(.15+.85*sin(j*pi/(len(line)-1))**.69)*(b*cos(a)+tangent*sin(a)))
            k=j*seg+i;l=j*seg+(i+1)%seg
            if j:fc.append((k-seg,l-seg,l,k))
    add(mat,pts,fc,None,True)
stage('portrait')
u,v=np.meshgrid(np.linspace(-pi,pi,131),np.linspace(0,.234,142))
face=xyz(u,v)
sheet('paper',29,face,np.stack([u/(2*pi)+.5,v/.234],axis=-1))
# Inked eyelashes trace the closed eyelids. The lips have one dark seam, no open mouths.
for sign in (-1,1):
    for z,rad,m in [(.110,.00057,31),(.132,.00086,30)]:
        l=[]
        for j in range(29):
            a=j/28;w=(.218+a*.551)*sign
            pt=xyz(w,z+(.00165 if z<.12 else -.00225)*cos(a*2*pi)+.0015*a)
            pt[1]-=.00046
            l.append(pt)
        curve(l,rad,m)
    # Ear helix and concha, with a thin seam of paper.
    a,r=np.meshgrid(np.linspace(0,2*pi,29),np.linspace(.001,1.,12))
    x=sign*(.0685+.009*r+.004*np.exp(-((r-.82)/.145)**2)-.005*r**6)
    y=.0035+.012*r*np.cos(a)+.003*r*np.sin(a)
    z=.096+.026*r*np.sin(a)
    sheet('auricle',29,np.stack((x,y,z),axis=-1),np.stack((r,r),axis=-1))
l=[]
for w in np.linspace(-.36,.36,39):
    a=abs(w)*.057
    pt=xyz(w,.047+.0018*g(a-.005,.004)-.0019*g(a-.022,.006))
    pt[1]-=.0026;l.append(pt)
curve(l,.00064,30)
# Black lacquer dish, incised rim, turned wooden base. No anatomy below the chin.
stage('tray')
lathe(35,(0,0,0),[(0,.001),(.080,.001),(.080,.009),(.086,.014),(.099,.021),(.103,.028),(.102,.03),(.096,.029),(.079,.018),(0,.016)],64)
lathe(3,(0,0,0),[(.102,.026),(.1034,.027),(.103,.028),(.102,.029)],64)
lathe(35,(0,0,.012),[(.048,0),(.056,.011),(.054,.017),(.045,.023),(.044,.038),(0,.038)],48)
stage('threads')
for z in [.012,.015]:
    lathe(34,(0,0,0),[(.085,z),(.087,z+.0017)],60)
# Folded talisman follows the temples, continuing down the back. Six faces share the same base mesh.
for index in range(6):
    stage('tag%d'%index)
    a,h=np.meshgrid(np.linspace(-.30,.30,12),np.linspace(.135,.228,30))
    q=xyz(a,h);q[:,:,1]-=.00185
    q[:,:,0]=a*.067
    q[:,:,1]-=.0035*np.maximum(0.,np.cos((h-.135)*62.))+.001*sin(index)*np.sin(a*7)
    u=(index+.02+.96*(a/.6+.5))/6
    uv=np.stack([u,(h-.135)/.093],axis=-1)
    sheet('front',32,q,uv)
    rearH=.086+(h-.135)*1.5
    p2=xyz(pi-a,rearH)
    p2[:,:,0]=a*.084;p2[:,:,1]+=.0041
    p2[:,:,2]-=.0
    sheet('reverse',32,p2,np.stack([((2*index+1)/6-u),(h-.135)/.093],axis=-1))
    # Binding strip wraps over the top.
    y=d=np.linspace(-.025,.040,20)
    a,yy=np.meshgrid(np.linspace(-.018,.018,5),y)
    sheet('headband',33 if index==5 else 37,np.stack([a,yy,.2354-.006*((yy-.008)/.033)**2-.0027*(a/.018)**2],axis=-1),np.stack([a,yy],axis=-1))
positions=[(-.615,-.014),(-.356,.437),(.0,.611),(.356,.437),(.615,-.014),(0.,-.708)]
def transforms(t):
    L=[]
    def put(name,geo,pos,rot=(0,0,0)):L.append((name,geo,pos,rot))
    for geo in ['bones','supper']:put(geo,geo,(0,0,0))
    put('Pendant','light',(0,0,3.35),(.017*cos(2.07*t),.071*sin(1.68*t),0))
    put('Journal','binding',(0,.023,.76))
    put('Turn','paper',(0,.023,.8043))
    put('Left page','inscription',(0,.023,.8037))
    for i,(x,y) in enumerate(positions):
        # Gaze of the first five converges on the observer, not on the lens in other shots.
        alpha=math.atan2(x,y+.39) if i!=5 else pi
        h=.76 if i!=5 or t>=7.75 else -4.1
        spin=(0,0,-alpha)
        put('Lacquer %s'%i,'tray',(x,y,h),spin)
        put('Silk %s'%i,'threads',(x,y,h),spin)
        tilt=[.12,-.10,.032,-.118,.079,-.032][i]
        q=.033*cos(i*1.66)-.015
        a=e(10.92,14.61,t) if i==5 else e(2.3+.8*i,3.21+.8*i,t)
        rot=(q+.028*(1.-a),tilt,-alpha+.052*sin(i*4.)+.061*(a-.5))
        put('Washi %d'%(i+1),'portrait',(x,y,h+.023),rot)
        put('Talisman %s'%i,'tag%d'%i,(x,y,h+.023),rot)
    return L
def shot(t):
    if t<7.75:
        u=e(1.48,7.06,t)
        a=-.821+1.656*u-.835*e(5.86,7.72,t)
        v=-.172*(1.-e(.16,2.48,t))-.032*e(5.94,7.69,t)
        eye=np.array([-.013*sin(t),-.661,.908+.008*cos(t*.88)])
        target=eye+np.array([sin(a),cos(a),v-.009])
        return eye,target,35.5+10*sin(u*pi)-20.9*e(5.72,7.69,t)
    if t<11.25:
        u=e(7.34,11.63,t)
        return mix((-.032,-.413,1.154),(.075,-.205,1.373),u),(.01,.025,.793),34.7+2.25*u
    if t<16.25:
        u=.042*e(11.07,13.93,t)+.958*e(12.87,16.25,t)
        # Retreat behind the sixth portrait. Never enter the shell of the model.
        x=.158*sin(u*pi*1.17)
        return (x,-.553-.79*u,1.101+.86*u),(.01,-.064-.26*u,.814+.068*u),21.7-4.48*u
    u=e(16.25,20.13,t)
    return mix((-.08043,-1.343,1.961),(-.049,-1.168,1.071),u),mix((.01,-.324,.882),(.006,-.761,.941),u),17.22+28.4*u
