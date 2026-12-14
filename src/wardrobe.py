"""Cut-and-sew mint jersey. UV distances are in model units; no image dependencies."""
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector
from core import D,Surface,polar,TAU,mix,clamp,smooth,stroke
from body import upper,shoulder
from palette import solid,node,wire

GROUP='30   /   Jersey'

def yarn(name,color,rib=False):
    m=solid(name,color,.77,.225,sheen=.19)
    coords=node(m,'TexCoord',-1640,0); split=node(m,'SeparateXYZ',-1450,0)
    wire(m,coords.outputs['UV'],split.inputs[0])
    def calc(kind,x,y,*inputs):
        n=node(m,'Math',x,y); n.operation=kind
        for socket,value in zip(n.inputs,inputs):
            if isinstance(value,(int,float)): socket.default_value=value
            else: wire(m,value,socket)
        return n.outputs[0]
    u=calc('MULTIPLY',-1240,200,split.outputs[0],TAU/(.022 if rib else .0138))
    v=calc('MULTIPLY',-1240,-45,split.outputs[1],TAU/.0113)
    wale=calc('COSINE',-1025,245,u)
    vee=calc('MULTIPLY_ADD',-822,50,wale,1.61,v)
    loop=calc('SINE',-624,100,vee)
    knit=calc('MULTIPLY_ADD',-427,190,loop,.15 if rib else .75,wale)
    bump=node(m,'Bump',-254,68); bump.inputs['Strength'].default_value=.57 if rib else .41
    bump.inputs['Distance'].default_value=.0029 if rib else .00175
    wire(m,knit,bump.inputs['Height']); bs=m.node_tree.nodes['Principled BSDF']
    wire(m,bump.outputs[0],bs.inputs['Normal'])
    dye=node(m,'TexNoise',-860,-284); dye.inputs['Scale'].default_value=160
    wire(m,coords.outputs['Object'],dye.inputs[0]); ramp=node(m,'ValToRGB',-585,-262)
    for e,k in zip(ramp.color_ramp.elements,[.68,1.32]): e.color=(*[x*k for x in color],1)
    wire(m,dye.outputs[0],ramp.inputs[0]); wire(m,ramp.outputs[0],bs.inputs['Base Color'])


def fabric(name,parent,rows,n,circumference,point,frame=None):
    s=Surface('Jersey','Rib'); last=None; scale=0
    for data in rows:
        pts=[point(t,*data[:-1]) for t in polar(n)]; row=s.ring(pts)
        if last:
            length=scale+sum((Vector(a)-Vector(b)).length for a,b in zip(pts,old))/n
            def uv(i):
                u=circumference/n
                return [(u*i,scale),(u*(i+1),scale),(u*(i+1),length),(u*i,length)]
            s.bridge(last,row,data[-1],uv=uv); scale=length
        old=pts; last=row
    # Flag off the mint bounce in the gloss pass of the small black facial features.
    s.finish(name,GROUP,parent,sub=2,frame=frame).visible_glossy=False


def thread(name,parent,paths,frame=None):
    s=Surface('Topstitch')
    for count,fn in paths:
        for i in range(count):
            path=[fn(TAU*(i+t)/count,lift) for t,lift in ((0,0),(.24,.0025),(.55,.0025),(.81,0))]
            stroke(s,path,.0041,n=6,axis=(0,0,1))
    s.finish(name,GROUP,parent,sub=0,frame=frame).visible_glossy=False


def chest(t,height,offset):
    # Measured bell, gently convex in elevation. Round off only the two ends
    # of the tapered panel. The upper return is buried in the head.
    u,v=sin(t),cos(t);h=height-.605
    z=height+(.077*u*u+.018*v)*max(0,1-h)**2
    w=1.181-.247*h+.029*sin(pi*h)+.014*sin(1.47*pi*h)
    d=.889-.058*h-.125*h*h
    cap=smooth((height-1.778)/.137)
    socket=.061*exp(-((z-1.345)/.206)**2)*u**12
    # The nape tucks in under the occiput, without flattening the temples.
    nape=.041*smooth((height-1.28)/.423)*max(0,-v)**3
    return u*(w+offset-.246*cap-socket),.004+.023*h-v*(d+offset-.193*cap)-nape,z


def shirt():
    rows=[(.635,-.136,0),(.612,-.098,0),(.604,-.062,0),(.609,-.031,0),(.627,-.012,0),(.657,0,0)]
    rows.extend((.692+1.093*i/28,0,0) for i in range(29))
    rows.extend([(1.82,0,0),(1.855,0,0),(1.889,0,0),(1.92,0,0)])
    fabric('Mint • crewneck','CHA',rows,128,7.18,chest)
    thread('Coverstitch • hem & neck','CHA',[(180,lambda t,k:chest(t,.684,.001+k)),(180,lambda t,k:chest(t,.662,k))])


def sleeve(side,tag,path,rotation,frame,tuck=0):
    # Follow the same centreline as the arm instead of aiming a straight
    # tube at the elbow. A softer tangent keeps the inner knit from folding.
    from arms import LENGTH
    from functools import lru_cache
    origin=shoulder(side);axis=(upper(side,1,0,0)-origin).normalized()
    inv=rotation.inverted();centres=[origin+inv@(p-path[0]) for p in path]
    @lru_cache(None)
    def station(u):
        k=max(0,u*mix(1.137,1.833,tuck))*(len(path)-1)/LENGTH;j=int(k)
        p=centres[j].lerp(centres[j+1],k-j)
        a=(centres[j+1]-centres[max(0,j-1)]).normalized()
        b=(centres[j+2]-centres[j]).normalized()
        a=a.lerp(b,k-j).normalized()
        if u<0:p+=u*a
        lip=smooth((u-.324)/.072)
        centre=(origin+axis*(1.137*u)).lerp(p,1-.02*(1-tuck)*(1-lip))
        return centre,axis.rotation_difference(axis.lerp(a,.92+.08*lip).normalized())
    def cap(t,u,r):
        deep=.006*cos(3*t-.7)+.003*sin(9*t+u*2)
        pleat=.015*sin(4*t+3*u)*smooth(u*4)*(1-smooth((u-.26)*8))
        centre,q=station(u)
        # The resting opening follows the paw. Preserve a little ease at
        # the top, but do not leave a dark open tunnel on either side.
        rest=.009*cos(t)**2+.024*smooth((.285-r)/.035)-.014
        ease=(deep+pleat)*(1-tuck)+tuck*rest
        # Turn the facing back close to the actual swollen paw section.
        # Keep the outer jersey and its stitch rows clear of the inner roll.
        inner=smooth((.294-r)/.032)*smooth((u-.333)/.064)
        arc=u*mix(1.137,1.833,tuck)/LENGTH
        paw=.222+.03*smooth((arc-.572)/.428)
        radius=mix(r+ease,paw+.0022+.31*(r-.245),inner)
        pt=upper(side,u,t,radius)-upper(side,u,t,0)
        pt-=axis*pt.dot(axis)
        pt.x-=side*.052*smooth((.4-u)/.33)*max(0,sin(t))*(1-tuck)
        pt.z-=.031*smooth((.33-u)/.42)*(.58+.42*sin(t))*(1-tuck)
        p=centre+q@pt
        # Roll the sleeve top down along the line of the cheek.
        p-=inv@Vector((0,0,.05*tuck*smooth((sin(t)+.15)/1.15)*smooth((.46-u)/.147)*(1-inner)))
        return p
    rows=[(-.223,.116,0),(-.149,.237,0),(-.035,.295,0),(.079,.32,0),(.171,.318,0),(.26,.309,0),(.33,.301,0),(.361,.297,0),(.375,.292,0),(.383,.292,0),(.39,.3,0),(.416,.302,0),(.452,.297,0),(.463,.291,0),(.466,.265,0),(.461,.247,0),(.43,.245,0),(.40,.245,0)]
    parent='Shoulder.'+tag
    fabric('Sleeve.'+tag,parent,rows,64,1.794,cap,frame)
    thread('Coverstitch.'+tag,parent,[(48,lambda t,k:cap(t,.379,.295+k)),(48,lambda t,k:cap(t,.409,.302+k))],frame)


def setup():
    yarn('Jersey',(.247,.529,.299)); yarn('Rib',(.219,.491,.274),True)
    solid('Topstitch',(.369,.699,.422),.81,.15)
    shirt()  # sleeves are generated by arms.solve, including the bind pose
