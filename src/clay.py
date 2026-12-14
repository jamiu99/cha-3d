"""Modelling vocabulary for the sticker set. All distances in CHA units, angles in degrees."""
from math import pi,sin,cos,sqrt,radians,exp
import itertools
import bpy
from mathutils import Vector as V, Euler, Matrix
from core import D,Surface,oval,stroke,signed,polar,link,smooth,mix
from palette import solid,node,wire,grain

COL='60   /   Story'; ids=itertools.count()
Z=(0,0,0); H='Head'; A='CHA'; W=None


def materials():
    vinyl=D.objects[A]['Vinyl']
    for name,rgb in {
        'Lemon':(1,.608,.016),'Mango':(1,.341,.018),'Honey':(.718,.194,.006),
        'Tomato':(.886,.035,.044),'Pulse':(.976,.01,.047),'Peach':(1,.205,.287),
        'Melon':(.947,.047,.067),'Juice':(.81,.016,.018),'Pith':(.78,.93,.365),
        'Leaf':(.051,.382,.096),'Lime':(.243,.634,.082),'Jade':(.008,.165,.047),
        'Seeds':(.023,.006,.003),'Jet':(.012,.013,.021),'Denim':(.022,.052,.107),
        'Abyss':(.008,.016,.04),'Leather':(.118,.043,.013),'Tan':(.53,.243,.063),
        'Lilac':(.311,.369,.562),'Metal':(.395,.494,.591),'Titanium':(.125,.156,.21),
        'Lagoon':(.009,.304,.396),'Pool':(.07,.584,.927),'Frost':(.424,.823,.997),
        'Foam':(.899,.956,1),'Linen':(.998,.819,.566),'Snow':(.931,.895,.799),
        'Duvet':(.181,.618,.372),'Gym knit':(.181,.618,.372),'Seafoam':(.446,.856,.552),'Piping':(.082,.379,.237),
        'Plum':(.157,.106,.17),'Shell':(.653,.503,.356),'Soot':(.04,.026,.026),
        'Sidewall':(.331,.246,.167),'Spring':(.997,.788,.082)}.items():
        if vinyl:
            rgb={'Sidewall':(.48,.309,.189),'Shell':(.94,.779,.56),
                 'Gym knit':(.141,.52,.217),'Piping':(.046,.297,.113)}.get(name,rgb)
        m=solid(name,rgb,.46,.29,.05); bs=m.node_tree.nodes['Principled BSDF']
        if name in ('Metal','Titanium','Lilac'):
            bs.inputs['Metallic'].default_value=.48;bs.inputs['Roughness'].default_value=.29
        if name in ('Seeds','Pulse','Juice','Leaf','Lime','Jet','Abyss','Pool'):
            bs.inputs['Coat Weight'].default_value=.29; bs.inputs['Roughness'].default_value=.26
        if name in ('Mango','Lemon','Duvet','Gym knit','Piping','Seafoam','Linen','Denim','Tan'):
            bs.inputs['Sheen Weight'].default_value=.23; grain(m,120,.43,.004)
        if vinyl and name in ('Gym knit','Piping'):
            bs.inputs['Roughness'].default_value=.61;bs.inputs['Sheen Weight'].default_value=0
        if name in ('Melon','Pith','Leaf'): grain(m,76,.4,.005)
        if name in ('Lemon','Spring','Pulse','Melon','Tomato','Gold'):
            bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=.135
    for name,rgb,core,rim in [('Ice',(.22,.702,1),.086,.59),('Pane',(.39,.864,1),.047,.41),('Soap',(.36,.74,1),.121,.814),('Spirit',(.481,.858,1),.578,.926),('Dew',(.119,.547,.984),.59,.854),('Haze',(.316,.206,.138),.18,.12)]:
        if vinyl and name=='Ice':core,rim=.055,.52
        m=solid(name,rgb,.19,.54,.21); bs=m.node_tree.nodes['Principled BSDF']
        if name=='Haze': bs.inputs['Coat Weight'].default_value=0;bs.inputs['Roughness'].default_value=1
        blend=node(m,'MixShader',426,116);trans=node(m,'BsdfTransparent',20,407)
        edge=node(m,'LayerWeight',-480,579);ramp=node(m,'MapRange',-162,612)
        ramp.inputs[3].default_value=core;ramp.inputs[4].default_value=rim
        wire(m,edge.outputs['Facing'],ramp.inputs[0]);wire(m,ramp.outputs[0],blend.inputs[0]);wire(m,trans.outputs[0],blend.inputs[1]);wire(m,bs.outputs[0],blend.inputs[2]);wire(m,blend.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])


def conceal(ob):
    # The body still has live look drivers. Suspend only the render switch
    # for a replaced piece so it can't reappear or shadow its replacement.
    if ob.animation_data:
        for driver in ob.animation_data.drivers:
            if driver.data_path=='hide_render' and not driver.mute:
                driver.mute=True;ob['story_hidden']=True
    ob.hide_render=True


def clear():
    import tumble
    tumble.reset()
    coll=D.collections.get(COL)
    if coll:
        items=list(coll.objects); data=[o.data for o in items if o.data]; D.batch_remove(ids=items+data)
    for name in ['CHA','Head','Grip.l','Grip.r','Shoulder.l','Shoulder.r']:
        D.objects[name].scale=(1,1,1)
    for o in bpy.context.scene.objects:
        if o.type in ('MESH','CURVES') and not o.name.startswith('FX •'):
            switched=o.type=='CURVES' or o.name.startswith(('Ears • ink','Coverstitch'))
            o.hide_render=bool(switched and D.objects[A]['Vinyl'])
            if o.get('story_hidden'):
                for driver in o.animation_data.drivers:
                    if driver.data_path=='hide_render':driver.mute=False
                del o['story_hidden']
                o.update_tag()


def tag(label): return f'{label} • {next(ids):04d}'

def put(o,at=Z,ang=Z,parent=A,scale=1):
    if parent is not None:
        if isinstance(parent,str):
            o.parent=D.objects[parent];o.matrix_parent_inverse=Matrix.Translation(-V(o.parent['bind']))
        else:o.parent=parent
    o.location=at
    if hasattr(ang,'to_euler'): o.rotation_euler=ang.to_euler()
    else: o.rotation_euler=tuple(map(radians,ang))
    o.scale=(scale,)*3 if isinstance(scale,(float,int)) else scale
    return o

def group(at=Z,ang=Z,parent=A,scale=1,label='Assembly'):
    return put(link(tag(label),None,COL),at,ang,parent,scale)

def shape(s,at=Z,ang=Z,parent=A,sub=1):
    return put(s.finish(tag(s.materials[0]),COL,None,sub),at,ang,parent)

def mesh(verts,faces,mat,at=Z,ang=Z,parent=A,bevel=0):
    s=Surface(mat)
    for v in verts:s.point(v)
    for f in faces:s.face(f)
    o=shape(s,at,ang,parent,0)
    if bevel:
        mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bevel;mod.segments=4;mod.harden_normals=True
        mod=o.modifiers.new('Flat planes','WEIGHTED_NORMAL');mod.keep_sharp=True
    else: o.data.shade_flat()
    return o

def plaque(path,depth,mat,at=Z,ang=Z,parent=A,bevel=.02):
    n=len(path); verts=[(x,y,z) for y in (-depth/2,depth/2) for x,z in path]
    faces=[list(range(n)),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(verts,faces,mat,at,ang,parent,bevel)

def box(at,dims,mat,r=.04,ang=Z,parent=A):
    x,y,z=[v/2 for v in dims]
    return plaque([(-x,-z),(x,-z),(x,z),(-x,z)],y*2,mat,at,ang,parent,r)

def ball(at,r,mat,ang=Z,parent=A,power=1,n=32):
    a,b,c=(r,r,r) if isinstance(r,(float,int)) else r
    s=Surface(mat); oval(s,lambda x,y,z:(a*signed(x,power),b*signed(y,power),c*signed(z,power)),n,n//2)
    return shape(s,at,ang,parent,1 if power<1 else 0)

def disc(at,r,d,mat,parent=A,ang=Z,b=.015,n=48):
    return plaque([(r*sin(t),r*cos(t)) for t in polar(n)],d,mat,at,ang,parent,b)

def tube(pts,r,mat,parent=A,axis=(0,1,0),loop=False,depth=1,n=12):
    s=Surface(mat); stroke(s,pts,r,n=n,axis=axis,loop=loop,depth=depth)
    return shape(s,parent=parent)

def hoop(at,r,width,mat,parent=A,ang=Z):
    g=group(at,ang,parent);tube([(r*sin(t),0,r*cos(t)) for t in polar(56)],width,mat,g,loop=True,n=16);return g

def line(a,b,r,mat,parent=A):
    vec=V(b)-V(a); axis=(1,0,0) if abs(vec.normalized().y)>.87 else (0,1,0)
    return tube([a,V(a).lerp(V(b),.5),b],r,mat,parent,axis)

def heart(at,r,mat='Pulse',ang=Z,parent=A):
    s=Surface(mat);last=None
    for a in range(-14,15):
        t=a*pi/29; k=cos(t)**.83
        def pt(q):
            return r*k*sin(q)**3,.47*r*sin(t),r*k*((13*cos(q)-5*cos(2*q)-2*cos(3*q)-cos(4*q))/16+.14)
        row=s.ring(pt(q) for q in polar(56))
        if last:s.bridge(last,row)
        else:s.face(row)
        last=row
    s.face(row);return shape(s,at,ang,parent)

def spark(at,r,mat='Lemon',ang=Z,parent=A,n=4):
    path=[]
    for i,t in enumerate(polar(2*n)):
        a=r*(.345 if i%2 else 1.);path.append((a*sin(t),a*cos(t)))
    return plaque(path,.32*r,mat,at,ang,parent,.089*r)

def rays(at,angles,radius,length,w,parent=A,mat='Lemon'):
    x,y,z=at
    for i,a in enumerate(angles):
        a=radians(a); d=V((sin(a),0,cos(a)))
        line(V(at)+radius*d,V(at)+(radius+length*(1-.28*(i%2)))*d,w,mat,parent)

def bead(at,r,mat='Soap',parent=A):
    g=group(at,parent=parent,scale=r);ball(Z,1,mat,parent=g,n=40)
    tube([(-.62+.07*i,-.719,.296+.056*i-.004*i*i) for i in range(6)],.074,'Glint',g)
    ball((.39,-.908,-.21),.091,'Glint',parent=g,n=16);return g
