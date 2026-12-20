"""Folded paper in object-local metres. No camera, lighting or Blender dependencies."""
import numpy as np

def triangles():
    faces = []
    def fold(coords):
        faces.append(coords)
    for side in [-1,1]:
        front=(-.078,.006*side,.069);back=(.065,.003*side,.072)
        keel=(0,.033*side,.002); top=(0,0,.152)
        wingtip=(.095,.242*side,.168);elbow=(-.007,.121*side,.105)
        for t in [(front,back,keel),(front,top,keel),(top,back,keel),(front,elbow,keel),(elbow,back,keel),(front,wingtip,elbow),(elbow,wingtip,back),(front,keel,(-.141,0,.241)),((-.141,0,.241),(-.127,.009*side,.202),(-.204,0,.189)),(keel,back,(.255,0,.191))]: fold(t)

    return np.asarray(faces,dtype=float)

def place(add_mesh, position, group=0, color=(.92,.019,.012,0)):
    for triangle in triangles():
        add_mesh("Origami",group,color,position+triangle,[(0,1,2)])
