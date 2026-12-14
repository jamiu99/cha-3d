import bpy
from core import D

def node(m,kind,x,y):
    n=m.node_tree.nodes.new('ShaderNode'+kind); n.location=(x,y); return n

def wire(m,out,inp):
    m.node_tree.links.new(out,inp)

def solid(name,rgb,rough=.5,spec=.28,coat=0.,sheen=0.):
    m=D.materials.new(name); m.use_nodes=True; m.diffuse_color=(*rgb,1)
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.name='Principled BSDF'
    next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL').name='Material Output'
    for k,v in {'Base Color':m.diffuse_color,'Roughness':rough,'Specular IOR Level':spec,'Coat Weight':coat,'Coat Roughness':.16,'Sheen Weight':sheen}.items():
        b.inputs[k].default_value=v
    return m

def grain(m,scale,strength,distance):
    tex=node(m,'TexNoise',-650,0); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=2.
    co=node(m,'TexCoord',-880,0); wire(m,co.outputs['Object'],tex.inputs[0]); bump=node(m,'Bump',-360,0)
    bump.inputs['Strength'].default_value=strength; bump.inputs['Distance'].default_value=distance
    wire(m,tex.outputs[0],bump.inputs['Height']); wire(m,bump.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Normal'])

def setup():
    m=solid('Ivory',(.887,.873,.839),.81,.22,sheen=.14); grain(m,165,.19,.003)
    base=m.node_tree.nodes['Principled BSDF']
    base.inputs['Emission Color'].default_value=(1.,.955,.894,1)
    base.inputs['Emission Strength'].default_value=.043
    solid('Concha',(.024,.02,.019),.8,.14)
    solid('Ink',(.005,.0042,.0038),.58,.17)
    solid('Throat',(.072,.008,.013),.82,.16)
    solid('Gum',(.235,.033,.034),.59,.21)
    m=solid('Petal',(.99,.237,.269),.39,.34,.09); grain(m,195,.16,.002)
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=(.76,.135,.154,1); b.inputs['Emission Strength'].default_value=.14
    m=solid('Rain',(.406,.775,.934),.132,.53,.32)
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['IOR'].default_value=1.335; b.inputs['Transmission Weight'].default_value=.76
    m=solid('Rhinarium',(.009,.0075,.006),.31,.36,.16); grain(m,220,.38,.003)
    solid('Nares',(.0006,.0005,.0004),.77,.04)
    m=solid('Glint',(.99,.99,1),.22,.24)
    bs=m.node_tree.nodes['Principled BSDF']; bs.inputs['Emission Color'].default_value=(1,1,1,1); bs.inputs['Emission Strength'].default_value=.95
    m=solid('Onyx',(.004,.0037,.0034),.28,.133,.061)
    m.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value=.074


def cheeks():
    # Object space is identical for the curve host and its skin; dye both layers.
    for name in ('Ivory','Fleece'):
        m=D.materials[name]; bs=m.node_tree.nodes['Principled BSDF']
        co=node(m,'TexCoord',-1710,770)
        def op(kind,pos,inp,offset=None):
            n=node(m,'VectorMath',pos,770); n.operation=kind; wire(m,inp,n.inputs[0])
            if offset is not None: n.inputs[1].default_value=offset
            return n.outputs['Value' if kind=='LENGTH' else 'Vector']
        mirror=op('ABSOLUTE',-1490,op('SUBTRACT',-1680,co.outputs['Object'],(0,2,0)))
        centered=op('SUBTRACT',-1280,mirror,(.597,3.015,2.485))
        dist=op('LENGTH',-858,op('MULTIPLY',-1060,centered,(2.96,.98,4.45)))
        ramp=node(m,'ValToRGB',-643,820); wire(m,dist,ramp.inputs[0]); ramp.color_ramp.interpolation='EASE'
        ramp.color_ramp.elements[0].color=(.84,.84,.84,1); ramp.color_ramp.elements[1].color=(0,0,0,1)
        knob=node(m,'Math',-340,814); knob.name='Blush'; knob.operation='MULTIPLY'; knob.inputs[1].default_value=0.
        wire(m,ramp.outputs[0],knob.inputs[0]); mix=node(m,'MixRGB',-105,805)
        mix.inputs[1].default_value=bs.inputs['Base Color'].default_value; mix.inputs[2].default_value=(1,.088,.116,1)
        wire(m,knob.outputs[0],mix.inputs[0])
        # A little baked occlusion only down inside the sculpted finger grooves.
        crease=node(m,'Attribute',-411,1200); crease.attribute_name='cleft'
        shadow=node(m,'MixRGB',-80,1150); shadow.inputs[2].default_value=(.092,.071,.058,1)
        wire(m,crease.outputs['Fac'],shadow.inputs[0]); wire(m,mix.outputs[0],shadow.inputs[1])
        # Dye only the grazing angles. For the nap use the skin normal carried
        # by each root, not the varying normals of individual strands.
        geo=node(m,'NewGeometry',-1680,1550); normal=geo.outputs['Normal']
        if name=='Fleece':
            roots=node(m,'Attribute',-1680,1880); roots.attribute_name='N_live'
            world=node(m,'VectorTransform',-1440,1840); world.vector_type='NORMAL'
            world.convert_from='OBJECT'; world.convert_to='WORLD'
            wire(m,roots.outputs['Vector'],world.inputs[0]); normal=world.outputs[0]
        dot=node(m,'VectorMath',-1220,1610); dot.operation='DOT_PRODUCT'
        wire(m,geo.outputs['Incoming'],dot.inputs[0]); wire(m,normal,dot.inputs[1])
        absolute=node(m,'Math',-1040,1360); absolute.operation='ABSOLUTE'; wire(m,dot.outputs['Value'],absolute.inputs[0])
        edge=node(m,'MapRange',-1000,1610); edge.interpolation_type='SMOOTHSTEP'
        for i,v in enumerate((.055,.582,1.,0.),1): edge.inputs[i].default_value=v
        wire(m,absolute.outputs[0],edge.inputs[0])
        def rim(color,y):
            mul=node(m,'MixRGB',-625,y); mul.blend_type='MULTIPLY'
            mul.inputs[2].default_value=(.87,.86,.854,1)
            wire(m,edge.outputs[0],mul.inputs[0]); wire(m,color,mul.inputs[1]);return mul.outputs[0]
        wire(m,rim(shadow.outputs[0],1460),bs.inputs['Base Color'])
        if name=='Fleece':
            col=node(m,'RGB',-900,2030); col.outputs[0].default_value=bs.inputs['Emission Color'].default_value
            wire(m,rim(col.outputs[0],1980),bs.inputs['Emission Color'])
