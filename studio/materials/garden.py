"""Linear surface colours with a fourth emission/water flag, shared by Cycles and GL."""
iron=(.041,.059,.069,0); wood=(.26,.123,.058,0); dark=(.04,.028,.026,0)
slate=(.08,.115,.122,0); stone=(.155,.172,.176,0); copper=(.40,.18,.055,0)
lamp=(1,.42,.105,5); amber=(1,.315,.063,2.4)
water=(.04,.07,.1,-1)

def make_library(bpy):
    cache = {}
    def get_material(name,col):
        # Cedar grain uses a different node graph. Identical surfaces share one material.
        key=(tuple(col),name=='Cedar')
        if key in cache:
            return cache[key]
        m=bpy.data.materials.new(name)
        m.use_nodes=True;m.diffuse_color=(*col[:3],1)
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*col[:3],1)
        bs.inputs['Roughness'].default_value=.12 if col[3]<0 else .31
        if col[3]>0:
            bs.inputs["Emission Color"].default_value=(*col[:3],1)
            bs.inputs["Emission Strength"].default_value=col[3]*2
        if col[3]<0 or name=='Cedar':
            nn=m.node_tree.nodes;ll=m.node_tree.links
            tex=nn.new('ShaderNodeTexNoise');tex.inputs["Scale"].default_value=3 if name=='Cedar' else 10
            bump=nn.new('ShaderNodeBump');bump.inputs["Distance"].default_value=.01
            coords=nn.new('ShaderNodeTexCoord')
            ll.new(coords.outputs['Object'],tex.inputs['Vector']);ll.new(tex.outputs['Fac'],bump.inputs['Height'])
            ll.new(bump.outputs['Normal'],bs.inputs['Normal'])
        cache[key]=m
        return m
    return get_material
