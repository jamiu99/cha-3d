"""Short-pile groom. Stable roots: scatter on the bind cage, then interpolate live position and normal.
The groom lives after subdivision, before object transforms. No particle cache or textures on disk.
"""
import bpy
from core import D,link
import palette


def attach(obj,density=30000,length=.024,radius=.00146,material='Fleece',direction=(0,0,-.67)):
    mesh=obj.data
    rest=mesh.attributes.get('bind_co') or mesh.attributes.new('bind_co','FLOAT_VECTOR','POINT')
    arm=obj.name.startswith('Forearm.')
    if arm:
        # A straight developed bind: don't bake one particular bent elbow's
        # crowded inside and sparse outside into all of the other gestures.
        from arms import SIDES,RINGS,LENGTH
        from mathutils import Vector
        coords=[]
        for i in range(0,len(mesh.vertices),SIDES):
            row=[v.co.copy() for v in mesh.vertices[i:i+SIDES]]
            center=sum(row,Vector())/SIDES
            x=(row[0]-center).normalized();y=(row[SIDES//4]-center).normalized()
            if i//SIDES<RINGS:
                palm=center;axis=x.cross(y);height=LENGTH*(i//SIDES)/(RINGS-1)
            else:height=LENGTH+(center-palm).dot(axis)
            for p in row:coords.extend(((p-center).dot(x),(p-center).dot(y),height))
        rest.data.foreach_set('vector',coords)
    else:rest.data.foreach_set('vector',[x for v in mesh.vertices for x in v.co])
    name='Pile / '+obj.name.split(' •')[0]+(' • ink' if material=='Sable' else '')
    loft=link(name,D.hair_curves.new(name),'40   /   Groom')
    loft.parent=obj
    if material=='Fleece':loft.visible_shadow=False
    loft.data.materials.append(D.materials[material])
    m=loft.modifiers.new('Velour   •   stable roots','NODES'); m.show_viewport=False
    ng=D.node_groups.new('Nap / '+obj.name,'GeometryNodeTree'); m.node_group=ng
    ng.interface.new_socket(name='Skin',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Plush',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def op(kind,x,y,inputs=None,**attrs):
        n=ng.nodes.new(kind); n.location=(x,y)
        for k,v in attrs.items(): setattr(n,k,v)
        for k,v in (inputs or {}).items():
            if isinstance(v,bpy.types.NodeSocket): ng.links.new(v,n.inputs[k])
            else: n.inputs[k].default_value=v
        return n
    def vop(kind,x,y,a,b):
        return op('ShaderNodeVectorMath',x,y,{0:a,1:b},operation=kind).outputs[0]
    def mathop(kind,x,y,a,b):
        return op('ShaderNodeMath',x,y,{0:a,1:b},operation=kind).outputs[0]
    def attr(name,x,y,kind='FLOAT_VECTOR'):
        return op('GeometryNodeInputNamedAttribute',x,y,{'Name':name},data_type=kind).outputs[0]
    def store(geo,name,value,x):
        return op('GeometryNodeStoreNamedAttribute',x,200,{'Geometry':geo,'Name':name,'Value':value},data_type='FLOAT_VECTOR').outputs[0]
    def rnd(lo,hi,x,y,seed):
        return op('FunctionNodeRandomValue',x,y,{'Min':lo,'Max':hi,'Seed':seed},data_type='FLOAT' if isinstance(lo,float) else 'FLOAT_VECTOR').outputs[0]
    skin=op('GeometryNodeObjectInfo',-1500,510,{'Object':obj}).outputs['Geometry']
    pos=op('GeometryNodeInputPosition',-1490,0).outputs[0]
    normal=op('GeometryNodeInputNormal',-1240,-70).outputs[0]
    signal=store(skin,'live',pos,-1250); signal=store(signal,'N_live',normal,-1020)
    if arm:
        # The comb follows adjacent live rings, including after shape keys.
        # Carry the final forearm tangent across the dome instead of aiming
        # every strand at the pole, which produces an end-on starburst.
        index=op('GeometryNodeInputIndex',-2250,-510).outputs[0]
        here=mathop('MINIMUM',-2060,-510,index,(RINGS-2)*SIDES)
        def sample(i,y):
            return op('GeometryNodeFieldAtIndex',-1570,y,{'Index':i,'Value':pos},data_type='FLOAT_VECTOR',domain='POINT').outputs[0]
        ahead=sample(mathop('ADD',-1815,-474,here,SIDES),-421)
        tangent=vop('SUBTRACT',-1307,-417,ahead,sample(here,-701))
        tangent=op('ShaderNodeVectorMath',-1090,-420,{0:tangent},operation='NORMALIZE').outputs[0]
        signal=store(signal,'toward_tip',vop('MULTIPLY',-915,-464,tangent,(1.08,)*3),-847)
    bind=op('GeometryNodeSetPosition',-800,200,{0:signal,'Position':attr('bind_co',-820,-50)}).outputs[0]
    mask=attr('nap',-780,-270,'FLOAT')
    if obj.name.startswith('Bun'):
        # Distribute enough stable roots for *closed* eyelids. Extend their nap
        # only on a blink. Animating length rather than density avoids popping.
        length_mask=mask
        for j,name in enumerate(('lid_l','lid_r')):
            fur=attr(name,-1360,-535-j*360,'FLOAT')
            blink=op('ShaderNodeValue',-1150,-670-j*360,name=name,label=name).outputs[0]
            grow=mathop('MULTIPLY',-950,-670-j*360,fur,blink)
            length_mask=mathop('MAXIMUM',-710+j*205,-660-j*180,length_mask,grow)
            mask=mathop('MAXIMUM',-1090+j*210,-358,mask,fur)
        bind=op('GeometryNodeStoreNamedAttribute',-804,456,{'Geometry':bind,'Name':'nap','Value':length_mask},data_type='FLOAT').outputs[0]
    threshold=mathop('GREATER_THAN',-555,-240,mask,.075)
    if obj.name.startswith('Brush'):
        threshold=op('GeometryNodeMaterialSelection',-570,-495,{'Material':D.materials['Band' if material=='Sable' else 'Ivory']}).outputs[0]
    pts=op('GeometryNodeDistributePointsOnFaces',-480,180,{'Mesh':bind,'Density':density,'Selection':threshold}).outputs[0]
    follow=op('GeometryNodeSetPosition',-200,180,{0:pts,'Position':attr('live',-285,-120)}).outputs[0]
    # A low frequency comb field breaks the nap into soft locks; tip direction has independent jitter.
    co=attr('bind_co',-100,-760); norm=attr('N_live',130,-300)
    noise=op('ShaderNodeTexNoise',90,-760,{'Vector':co,'Scale':24.,'Detail':2.}).outputs['Color']
    tuft=vop('SUBTRACT',300,-680,noise,(.5,.5,.5))
    flow=vop('ADD',330,-300,norm,attr('toward_tip',119,-494) if arm else direction)
    ivory=material=='Fleece' and not arm
    clump,jitter=(.805,.217) if arm else ((1.03,.252) if ivory else (1.19,.28))
    comb=vop('ADD',535,-345,flow,vop('MULTIPLY',525,-680,tuft,(clump,)*3))
    aim=vop('ADD',765,-335,comb,rnd((-jitter,)*3,(jitter,)*3,735,-645,4))
    rot=op('FunctionNodeAlignRotationToVector',962,-260,{'Vector':aim},axis='Z').outputs[0]
    # Vary the reach of groups of fibres as well as individual tips. A few long
    # strands give the small silhouette a soft edge without inflating the skull.
    if ivory:noise=mathop('MULTIPLY',160,-1080,noise,.766)
    locks=mathop('ADD',350,-1080,noise,.597 if ivory else .48)
    size=mathop('MULTIPLY',900,-1120,locks,rnd(.54,1.51,680,-1280,11))
    scale=mathop('MULTIPLY',1040,-585,attr('nap',786,-930,'FLOAT'),size)
    curve=op('GeometryNodeCurveQuadraticBezier',250,540,{'Resolution':3,'Start':(0.,0.,-.0018),'Middle':(.15*length,0,.52*length),'End':(0,0,length)}).outputs[0]
    taper=op('ShaderNodeSeparateXYZ',235,805,{0:pos}).outputs['Z']
    taper=mathop('SUBTRACT',650,790,radius,mathop('MULTIPLY',445,810,taper,radius*.904/length))
    strand=op('GeometryNodeSetCurveRadius',850,540,{0:curve,'Radius':taper}).outputs[0]
    strand=op('GeometryNodeSetMaterial',1060,540,{0:strand,'Material':D.materials[material]}).outputs[0]
    hair=op('GeometryNodeInstanceOnPoints',1310,165,{'Points':follow,'Instance':strand,'Rotation':rot,'Scale':scale}).outputs[0]
    hair=op('GeometryNodeRealizeInstances',1530,140,{0:hair}).outputs[0]
    op('NodeGroupOutput',1740,140,{0:hair})


def paw_light():
    # Let the opaque cage cast the shadow, not a dense second noisy layer of
    # end-on fibres. Tint the undercoat to compensate and isolate it from blush.
    skin=D.materials['Ivory'].copy();skin.name='Ivory · paws'
    fibres=D.materials['Fleece'].copy();fibres.name='Fleece · paws'
    for material,colour in [(skin,(.688,.673,.647,1)),(fibres,(.625,.614,.595,1))]:
        for node in material.node_tree.nodes:
            if node.type=='MIX_RGB' and node.blend_type=='MIX' and not node.inputs[1].is_linked:
                node.inputs[1].default_value=colour
            if node.type=='MIX_RGB' and node.blend_type=='MULTIPLY':
                node.inputs[2].default_value=(.924,.91,.893,1)
            if node.type=='MAP_RANGE':
                node.inputs[1].default_value=.0;node.inputs[2].default_value=.78
    fibres.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.21
    for tag in 'lr':
        D.objects['Forearm.'+tag].data.materials[0]=skin
        loft=D.objects['Pile / Forearm.'+tag];loft.visible_shadow=False
        loft.data.materials[0]=fibres
        for node in loft.modifiers[0].node_group.nodes:
            if node.bl_idname=='GeometryNodeSetMaterial':node.inputs['Material'].default_value=fibres


def fibre_tone():
    # Keep the full shaft near milk white. Never use dark individual hairs
    # for occlusion: the base casts the shadows, including at the jaw.
    for name,strength in [('Fleece',1.),('Fleece · paws',.68)]:
        m=D.materials[name];base=m.node_tree.nodes['Principled BSDF'].inputs['Base Color']
        hair=palette.node(m,'HairInfo',-860,2500)
        tone=palette.node(m,'ValToRGB',-550,2500)
        palette.wire(m,hair.outputs['Random'],tone.inputs[0])
        stops=tone.color_ramp.elements;stops.new(.15);stops.new(.42)
        for stop,v in zip(stops,(.922,.96,.993,1.023)):stop.color=(v,v,v,1)
        multiply=palette.node(m,'MixRGB',-250,2200);multiply.blend_type='MULTIPLY'
        multiply.inputs[0].default_value=strength
        palette.wire(m,base.links[0].from_socket,multiply.inputs[1])
        palette.wire(m,tone.outputs[0],multiply.inputs[2]);palette.wire(m,multiply.outputs[0],base)


def setup():
    mat=palette.solid('Fleece',(.787,.78,.766),.78,.17,sheen=.19)
    bs=mat.node_tree.nodes['Principled BSDF']; bs.inputs['Emission Color'].default_value=(.966,.957,.934,1)
    bs.inputs['Emission Strength'].default_value=.017
    # Blend the interpolated skin normal into the pile's optical normal. The
    # macro shading reads as one surface without losing individual fibre tips.
    roots=palette.node(mat,'Attribute',-1080,-720);roots.attribute_name='N_live'
    world=palette.node(mat,'VectorTransform',-860,-720);world.vector_type='NORMAL'
    world.convert_from='OBJECT';world.convert_to='WORLD'
    geo=palette.node(mat,'NewGeometry',-860,-480)
    combine=palette.node(mat,'MixRGB',-610,-580);combine.inputs[0].default_value=.49
    palette.wire(mat,roots.outputs['Vector'],world.inputs[0]);palette.wire(mat,world.outputs[0],combine.inputs[2])
    palette.wire(mat,geo.outputs['Normal'],combine.inputs[1]);palette.wire(mat,combine.outputs[0],bs.inputs['Normal'])
    from cha import set_expression
    set_expression(blink_l=1,blink_r=1)
    for o in list(D.objects):
        if o.name.startswith(('Bun','Hip')): attach(o,76500,.0185,.00107)
        if o.name.startswith('Forearm.'): attach(o,86700,.017,.00102)
        if o.name.startswith('Brush'):
            for mat in ['Fleece','Sable']: attach(o,59500,.023,.00121,mat,(-.47,.22,-.41))
    set_expression()
