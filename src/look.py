"""Two finishes on the same sculpt. The actual switch is stored in the file.
CHA > Custom Properties > Vinyl (off: A, on: B); no handlers or autorun.
"""
import bpy
from core import D,smooth
from palette import node,wire


def switch(channel,path):
    f=channel.driver_add(path);d=f.driver;d.type='AVERAGE'
    v=d.variables.new();v.type='SINGLE_PROP';v.name='vinyl'
    v.targets[0].id=D.objects['CHA'];v.targets[0].data_path='["Vinyl"]'


def set_look(key):
    if key not in ('A','B'):raise ValueError('look: A / B')
    obj=D.objects['CHA'];obj['Vinyl']=key=='B';obj.update_tag()
    bpy.context.view_layer.update()


def channel(m,mix):
    # For the two exception materials the expression can fade the vinyl
    # override out. The look switch itself remains live over baked motion.
    if m.name in ('Petal','Corneal catch'):
        mask=node(m,'Math',64,344);mask.operation='MULTIPLY';mask.name='Quiet'
        mask.label='B  ×  neutral';mask.inputs[1].default_value=1
        wire(m,mask.outputs[0],mix.inputs[0]);switch(mask.inputs[0],'default_value')
    else:switch(mix.inputs[0],'default_value')


def expression(p,frame):
    # Small neutral aperture stays white. Fade through rose on opening;
    # a round O or a tongue-out can be large even at modest jaw travel.
    mouth=max(smooth((p['jaw_open']-.235)/.215),p['mouth_o'],p['wail'],p['tongue_out'])
    wet=max(smooth((p['gleam']-.41)/.41),p['tear'],p['stars'],smooth((p['smile']-.62)/.34))
    for name,amount in [('Petal',mouth),('Corneal catch',wet)]:
        mat=D.materials.get(name)
        if not mat or 'Quiet' not in mat.node_tree.nodes:continue  # bind before setup
        quiet=mat.node_tree.nodes['Quiet'].inputs[1]
        quiet.default_value=1-amount
        if frame is not None:quiet.keyframe_insert('default_value',frame=frame)


def finish(name,color,rough=.72,spec=.24,fill=0.):
    # The second shader belongs to this material, so both looks survive
    # Save As, linking and appending. Never swap geometry or lights.
    m=D.materials[name];tree=m.node_tree;out=tree.nodes['Material Output']
    a=tree.nodes['Principled BSDF'];b=node(m,'BsdfPrincipled',30,-820);b.label='B  /  vinyl'
    for k,v in [('Base Color',(*color,1)),('Roughness',rough),('Specular IOR Level',spec),
                ('Emission Color',(*color,1)),('Emission Strength',fill)]:b.inputs[k].default_value=v
    if name=='Ivory':
        blush=node(m,'MixRGB',-280,-650);blush.inputs[1].default_value=(*color,1)
        blush.inputs[2].default_value=(.97,.18,.206,1)
        wire(m,tree.nodes['Blush'].outputs[0],blush.inputs[0])
        attr=node(m,'Attribute',-490,-1030);attr.attribute_name='concha'
        well=node(m,'MixRGB',-195,-1020);well.inputs[2].default_value=(.426,.413,.405,1)
        # Evaluate the right bowl in head coordinates per shading point.
        # A vertex-painted gradient would follow the divergent crown loops.
        co=node(m,'TexCoord',-1570,-1240).outputs['Object']
        centre=node(m,'VectorMath',-1350,-1240);centre.operation='SUBTRACT'
        centre.inputs[1].default_value=(.945,0,3.305);wire(m,co,centre.inputs[0])
        radii=node(m,'VectorMath',-1130,-1240);radii.operation='MULTIPLY'
        radii.inputs[1].default_value=(1/.158,0,1/.097);wire(m,centre.outputs[0],radii.inputs[0])
        dist=node(m,'VectorMath',-906,-1240);dist.operation='LENGTH';wire(m,radii.outputs[0],dist.inputs[0])
        rim=node(m,'ValToRGB',-702,-1250);rim.color_ramp.interpolation='EASE'
        rim.color_ramp.elements[0].color=(.73,.73,.73,1);rim.color_ramp.elements[1].color=(0,0,0,1)
        lip=rim.color_ramp.elements.new(.48);lip.color=(.61,.61,.61,1);wire(m,dist.outputs['Value'],rim.inputs[0])
        axes=node(m,'SeparateXYZ',-1120,-1440);wire(m,co,axes.inputs[0])
        front=node(m,'MapRange',-906,-1470);front.interpolation_type='SMOOTHSTEP'
        front.inputs[1].default_value=-.045;front.inputs[2].default_value=-.204;wire(m,axes.outputs['Y'],front.inputs[0])
        cavity=node(m,'Math',-410,-1230);cavity.operation='MULTIPLY_ADD'
        for i,s in enumerate((rim.outputs[0],front.outputs[0],attr.outputs['Fac'])):wire(m,s,cavity.inputs[i])
        wire(m,cavity.outputs[0],well.inputs[0]);wire(m,blush.outputs[0],well.inputs[1]);wire(m,well.outputs[0],b.inputs['Base Color'])
    mix=node(m,'MixShader',420,0);mix.label='CHA  •  A / B';out.location=(671,0)
    channel(m,mix)
    wire(m,a.outputs[0],mix.inputs[1]);wire(m,b.outputs[0],mix.inputs[2]);wire(m,mix.outputs[0],out.inputs['Surface'])
    return b


def setup():
    root=D.objects['CHA'];root['Vinyl']=True
    root.id_properties_ui('Vinyl').update(description='A • Velour / B • Vinyl',default=True)
    for o in D.objects:
        if o.type=='CURVES' or o.name.startswith(('Ears • ink','Coverstitch')):
            for attr in ('hide_render','hide_viewport'):switch(o,attr)
    for name in ('Ivory','Ivory · paws'):finish(name,(.887,.874,.87),.72,.235,.035)
    for name in ('Jersey','Rib'):finish(name,(.139,.462,.125),.79,.18,.105)
    finish('Onyx',(.003,.003,.004),.39,.18)
    # The quiet vinyl eye retains only the softbox. On expressive eyes
    # reveal the catches without changing the shared tear/sweat highlights.
    glint=D.materials['Glint'].copy();glint.name='Corneal catch'
    for tag in 'lr':D.objects['Eye.'+tag+' • cabochon'].data.materials[1]=glint
    tree=glint.node_tree;mix=node(glint,'MixShader',360,0)
    channel(glint,mix)
    wire(glint,tree.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
    wire(glint,node(glint,'BsdfTransparent',0,-520).outputs[0],mix.inputs[2])
    wire(glint,mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    gold=D.materials['Sparkle'];tree=gold.node_tree;mix=node(gold,'MixShader',360,0)
    channel(gold,mix)
    wire(gold,node(gold,'BsdfTransparent',0,-520).outputs[0],mix.inputs[1])
    wire(gold,tree.nodes['Principled BSDF'].outputs[0],mix.inputs[2])
    wire(gold,mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    for name in ('Rhinarium','Nares'):finish(name,(.005,.004,.005),.37,.26)
    finish('Petal',(.965,.957,.949),.66,.13,.73)
    finish('Band',(.003,.003,.004),.51,.23)
    for name in ('Jersey','Rib'):
        m=D.materials[name];ao=node(m,'AmbientOcclusion',330,-1040)
        ao.inputs['Distance'].default_value=.125;ao.samples=8
        # Limit green colour bleed onto the lower jaw and sleeve openings.
        bounce=node(m,'LightPath',-380,-1540).outputs['Is Diffuse Ray']
        for j,bs in enumerate(n for n in list(m.node_tree.nodes) if n.type=='BSDF_PRINCIPLED'):
            color=bs.inputs['Base Color'];shade=node(m,'MixRGB',-130,-1250-j*240)
            shade.blend_type='MULTIPLY';shade.inputs[0].default_value=.82
            if color.is_linked:wire(m,color.links[0].from_socket,shade.inputs[1])
            else:shade.inputs[1].default_value=color.default_value
            wire(m,ao.outputs['Color'],shade.inputs[2])
            dye=node(m,'HueSaturation',109,-1260-j*290)
            dye.inputs['Saturation'].default_value=.51
            dye.inputs['Value'].default_value=.87
            wire(m,shade.outputs[0],dye.inputs['Color']);wire(m,bounce,dye.inputs['Fac'])
            wire(m,dye.outputs[0],color)
    set_look('B')
