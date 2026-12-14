"""Switchable sculpted accents. All components follow the head in 3D, not the camera."""
from math import pi,sin,cos,sqrt
from core import Surface,stroke,oval,polar,smooth
from palette import solid


def materials():
    gold=solid('Sunshine',(1,.49,.017),.27,.33,.17)
    b=gold.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value=(1,.45,.01,1); b.inputs['Emission Strength'].default_value=.57
    sparkle=gold.copy();sparkle.name='Sparkle'
    solid('Cherry',(.97,.021,.092),.28,.32,.29)
    water=solid('Splash',(.176,.68,.995),.154,.46,.26)
    water.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.49


def mode(p):
    name=max(('squeeze','hearts','spin','stars'),key=p.get)
    return name if p[name]>=.5 else None


def finish(s,name,visible,frame):
    obj=s.finish('FX • '+name,'11   /   Expressions',frame=frame)
    obj.hide_render=obj.hide_viewport=not visible
    if frame is not None:
        for key in ('hide_render','hide_viewport'): obj.keyframe_insert(data_path=key,frame=frame)


def jewel(s,centre,outline,front):
    # Puffed enamel. Supporting rings keep the points legible after subdivision.
    x,y,z=centre; last=None
    for r,h in ((.84,0),(1,.013),(1,.028),(.93,.042),(.52,.052),(.14,.056)):
        row=s.ring((x+r*u,y+front-h,z+r*v) for u,v in outline)
        if last: s.bridge(last,row)
        else: s.face(row)
        last=row
    s.face(last)


def eyes(p,frame,skin,eye_point):
    chevrons=Surface('Ink'); hearts=Surface('Cherry'); stars=Surface('Sunshine'); swirl=Surface('Ink')
    for side in (-1,1):
        x0,z0=eye_point(side,p); y0=skin(x0,z0,p)
        path=[]
        for i in range(-10,11):
            t=i/10; x=x0+side*(.191*abs(t)-.093); z=z0+.103*t
            path.append((x,skin(x,z,p)-.04,z))
        stroke(chevrons,path,.042,n=16)
        path=[]
        for i in range(77):
            t=i/76; theta=pi*(3.97*t+.5); r=.018+.133*t
            x=x0+side*r*cos(theta); z=z0+r*sin(theta)
            path.append((x,skin(x,z,p)-.041,z))
        stroke(swirl,path,.023,n=12)
        heart=[(.149*sin(t)**3,.0099*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))+.019) for t in polar(56)]
        jewel(hearts,(x0,y0,z0),heart,-.035)
        points=[]
        for i,t in enumerate(polar(10)):
            r=.118 if i%2==0 else .052
            points.append((r*sin(t),r*cos(t)))
        shape=[]
        for i,(x,z) in enumerate(points):
            for j in (-1,0,1):
                u,v=points[(i+j)%10]; shape.append((.89*x+.11*u,.89*z+.11*v))
        jewel(stars,(x0,y0,z0),shape,-.058)
    # A happy squeeze has no visible cornea. Put a little four-ray flash
    # outside each closed eye instead of drawing dots through the eyelids.
    flashes=Surface('Sparkle')
    for side in (-1,1):
        x,z=eye_point(side,p);x+=side*.218;z+=.139
        outline=[(.058*sin(t)**3,.083*cos(t)**3) for t in polar(28)]
        jewel(flashes,(x,skin(x,z,p),z),outline,-.012)
    active=mode(p)
    happy=(active=='squeeze' or (not active and min(p['blink_l'],p['blink_r'],p['eye_smile'])>.89))
    finish(flashes,'twinkle',happy and p['smile']>.76 and p['sweat']<.5,frame)
    for name,surface in [('squeeze',chevrons),('stars',stars),('hearts',hearts),('spin',swirl)]:
        finish(surface,name,active==name,frame)


def marks(p,frame,skin,eye_point):
    # Twin tear trails conform to both cheeks as they swell. A narrow glint is
    # carried along the stream, not composited on top of the finished render.
    water=Surface('Splash','Glint')
    for side in (-1,1):
        x0,z0=eye_point(side,p)
        def centre(t):
            return x0+side*(.027+.077*t+.013*sin(8*t)),z0-.087-.535*t
        prev=None; glints=[]
        for i in range(37):
            t=i/36; x,z=centre(t)
            bulb=sqrt(max(.002,1-max(0,(t-.823)/.177)**2))
            r=(.094+.012*cos(t*11)-.011*sin(5*t)+.012*smooth((t-.67)/.14))*bulb
            def point(a):
                u=x+r*sin(a); v=z+.02*sin(a)**2*(1-t)
                return u,skin(u,v,p)-.044-.054*bulb*cos(a),v
            row=water.ring(point(a) for a in polar(28))
            if prev: water.bridge(prev,row)
            else: water.face(row)
            if 4<=i<=28: glints.append(point(-.36))
            prev=row
        water.face(row); stroke(water,glints,.009,1)
        x,z=centre(.012)
        oval(water,lambda u,v,w:(x+.13*u,skin(x+.13*u,z,p)-.048+.048*v,z+.039*w+.02*u*u),32,18)
        x,z=centre(.854)
        oval(water,lambda u,v,w:(x-.042+.013*u,skin(x-.042,z,p)-.095+.008*v,z+.018*w),16,10,1)
    finish(water,'rivers',p['rivers']>=.5,frame)

    sweat=Surface('Splash','Glint')
    def droplet(u,v,w):
        x=.662+.086*u*(1-.52*w); z=2.76+.165*w
        return x,skin(x,z,p)-.061+.057*v,z
    oval(sweat,droplet,36,24)
    stroke(sweat,[droplet(-.36,-.94,.08-.5*i/10) for i in range(11)],.012,1)
    finish(sweat,'sweat',p['sweat']>=.5,frame)

    lines=Surface('Ink')
    for j in range(3):
        path=[]
        for i in range(11):
            t=i/10; x=.496+.092*j-.027*t; z=3.24-.035*j-(.254+.037*j)*t
            path.append((x,skin(x,z,p)-.033,z))
        stroke(lines,path,[.02+.008*i/10 for i in range(11)])
    finish(lines,'stress',p['stress']>=.5,frame)
