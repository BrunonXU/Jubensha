"""Lamp positions and the warm/cool Cycles rig."""
from animation.swing import V
LAMPS=[(-2.67,1.52,2.07),(3.71,2.78,1.92),(-.03,5.65,2.23),(-5.21,4.63,1.54)]

def lighting(bpy,new):
    from mathutils import Vector
    def light(name,p,power,col,size,to=None):
        l=bpy.data.lights.new(name,'AREA' if to else 'POINT')
        ob=new(name,l,p);l.energy=power;l.color=col
        if to:
            l.shape='DISK';l.size=size;ob.rotation_euler=(Vector(to)-ob.location).to_track_quat('-Z','Y').to_euler()
        else:l.shadow_soft_size=size
        return ob
    for p in LAMPS:light("Lantern",V(p)+(0,-.225,0),68,(1,.348,.097),.36)
    light("Moon",(-3,4,7),1800,(.22,.53,1),4,(.5,0,.5))
    light("Paper bounce",(1.4,-1.3,3),250,(1,.51,.34),2,(.94,0,.5))
    spill=light("Screen light",(-2.2,6.15,1.4),270,(1,.304,.068),1.4,(-2.2,3,.1))
    return spill
