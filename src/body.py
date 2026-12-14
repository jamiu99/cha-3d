"""The seat and both stumpy feet share one closed cage, including in a sit."""
from math import sin,cos,pi,sqrt,exp,radians
from mathutils import Vector,Euler
import numpy as np
from core import Surface,rectangle,polar,signed,mix,smooth

GROUP='20   /   Plush'
SIDES=((-1,'l'),(1,'r'))
TAIL_ROOT=(0,.718,.571)


def round_join(s,blend):
    """Fair the two oval openings only. Keep the belly, hems and soles fixed."""
    co=np.asarray(s.verts);weight=np.zeros((len(co),1))
    for i,w in blend.items():weight[i]=w
    quads=np.array([f for f in s.faces if len(f)==4]);a=quads.ravel();b=np.roll(quads,1,axis=1).ravel()
    p=np.concatenate([a,b]);q=np.concatenate([b,a]);count=np.bincount(p)[:,None]
    for _ in range(19):
        avg=np.column_stack([np.bincount(p,weights=axis[q]) for axis in co.T])/count
        co+=weight*(avg-co)
    s.verts=co.tolist()


def trousers(legs,frame=None):
    # Below the hem use ellipsoidal coordinates about the left-right axis.
    # The belly itself never rotates with a thigh. Slide each socket along
    # the underside instead, leaving the midline and the hip equator intact.
    s=Surface('Ivory');grid={};blend={}
    n=30;m=40;inner=6;outer=28;rim=14
    def shell(i,j):
        pitch=legs['r' if i>=0 else 'l'][0]
        u=1.55*i/n
        advance=smooth(abs(pitch)/87)*smooth(abs(i)/inner)
        offset=-.94*advance*(1 if pitch>0 else -1)
        arc=1.116-.586*advance
        t=abs(j)/rim; sign=1 if j>=0 else -1
        a=offset+sign*t*arc if t<=1 else mix(offset+sign*arc,sign*pi,(abs(j)-rim)/(m-rim))
        k=cos(u)*cos(a)
        # The rounded white seat is shallower than a hemisphere. The top
        # half tapers inside the bell while the underside bridges both feet.
        roll=.055*cos(u)*sin(a)**2*max(0,cos(a))
        return 1.143*sin(u),.012+.797*cos(u)*sin(a),.59-(.44 if k>0 else .427)*k+roll
    for i in range(-n,n+1):
        for j in range(-m,m):
            if inner<abs(i)<outer and -rim<j<rim:continue
            x,y,z=shell(i,j)
            grid[i,j]=s.point((x,y,z),1-smooth((z-.554)/.092))
            border=max(inner-abs(i),abs(i)-outer,abs(j)-rim)
            if 0<=border<4:blend[grid[i,j]]=.72*smooth(1-border/4)
        grid[i,m]=grid[i,-m]
        if abs(i)==n:s.face([grid[i,j] for j in range(-m,m)])
    for i in range(-n,n):
        for j in range(-m,m):
            if inner<abs(i+.5)<outer and -rim<=j<rim:continue
            s.face([grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]])

    for side,tag in SIDES:
        edge=rectangle(grid,*((inner,outer) if side==1 else (-outer,-inner)),-rim,rim)
        pitch,splay=legs[tag]
        # The sole is a rigid oval; a moving fillet blends it into the hip.
        # Keep the sole squat on the way through the seated position.
        theta=radians(pitch);stride=smooth(abs(pitch)/65);sit=smooth((pitch-59)/27)
        rot=Euler((-theta,-side*radians(splay),0)).to_quaternion()
        centre=Vector((side*(.776+.32*sin(radians(splay))),
                       .019-(.39+.56*stride)*sin(theta),
                       .182+.218*sit-.188*stride*(1-sit)))
        def foot(t,h,w,d,groove):
            u,v=signed(sin(t),.95),signed(cos(t),.96)
            instep=(.856-.106*max(0,-side*u)**2*(1-stride))*w
            return centre+rot@Vector((instep*u,(d*(.81-.28*stride))*v,
                                       h+.011*side*u*(1-stride)*smooth((h+.14)/.18)))
        prev=edge
        angles=list(polar(len(edge)))
        def add(pts,shade=0):
            nonlocal prev
            ring=s.ring(pts)
            for v,t in zip(ring,angles):
                crease=exp(-((abs(sin(t))-.296)/.079)**2)*max(0,-cos(t))**3*shade
                s.nap[v]=1-.75*crease;s.shade[v]=crease
            s.bridge(prev,ring);prev=ring
        for step in range(1,10):
            k=step/9;pts=[]
            for j,t in zip(edge,angles):
                a=Vector(s.verts[j]);b=foot(t,.066,.353,.554,.05)
                outside=side*sin(t)
                # The medial crease rises off the low centre of the abdomen;
                # keep the lateral arc full until it rounds into the foot.
                p=a.lerp(b,k)
                p.x+=side*(.012*max(0,outside)+.043*max(0,-outside))*sin(pi*k)*(1-stride)
                p.z-=.012*sin(pi*k)*(1-outside**2)*(1-stride)
                p.y+=.024*cos(t)*sin(pi*k)
                pts.append(p)
            add(pts)
            for v in prev:blend[v]=.72*smooth((1.09-k)/.32)
        for h,w,d,toes in [(.014,.335,.525,.46),(-.04,.309,.488,.89),(-.09,.267,.423,1.08),
                           (-.128,.215,.355,.79),(-.152,.157,.269,.29),(-.163,.097,.161,0),(-.164,.04,.078,0)]:
            add([foot(t,h,w,d,toes) for t in angles],.61*toes)
        s.face(prev)
    round_join(s,blend)
    s.finish('Hip • seamless feet',GROUP,'CHA',sub=2,frame=frame)


def shoulder(side):
    return Vector((side*.786,.048,1.678))


def upper(side,u,angle,radius):
    # u is distance along upper arm. +angle is towards the outside from front.
    theta=.824
    r=sin(angle)*radius
    return shoulder(side)+Vector((side*(sin(theta)*u+cos(theta)*r),-cos(angle)*radius-.09*u,-cos(theta)*u+sin(theta)*r))
