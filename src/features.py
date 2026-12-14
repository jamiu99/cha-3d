"""Sculpt the ears directly out of the head; inset the two black concha marks."""
from math import pi,sin,cos,sqrt,exp
from core import Surface,polar,mix,stroke,smooth,D


def nose():
    s=Surface('Rhinarium','Nares'); n=56
    def pt(x,z,h=0,back=False):
        d=sqrt(max(0,1-x*x-z*z))
        return .133*x*(1+.105*z),-1.078+(.115 if back else -.115)*d+h,2.57+.113*z
    eq=s.ring(pt(sin(t),cos(t)) for t in polar(n))
    prev=eq
    for j in range(1,12):
        r=cos(j*pi/24)
        row=s.ring(pt(r*sin(t),r*cos(t),back=True) for t in polar(n)); s.bridge(prev,row); prev=row
    s.face(prev)
    seam=[s.point(pt(0,-cos(j*pi/20))) for j in range(1,20)]
    for side in (-1,1):
        prev=[eq[side*i%n] for i in range(n//2+1)]+seam
        base=[]
        for j in prev:
            x,y,z=s.verts[j]; z=(z-2.57)/.113; x=x/.133/(1+.105*z)
            base.append((x,z))
        for k in range(1,11):
            a=k/10
            row=[]
            for i,(x,z) in enumerate(base):
                t=(i-2)*2*pi/len(prev)
                row.append(s.point(pt(mix(x,side*(.48+.131*sin(t)+.025*cos(t)),a),mix(z,-.226+.169*cos(t),a))))
            s.bridge(prev,row); prev=row
        for r,h,m in [(1,-.001,0),(.83,0,0),(.76,.005,0),(.7,.018,1),(.4,.04,1)]:
            row=s.ring(pt(side*(.48+r*(.131*sin(t)+.025*cos(t))),-.226+r*.169*cos(t),h) for t in (u-4*pi/len(prev) for u in polar(len(prev))))
            s.bridge(prev,row,m); prev=row
        s.face(prev,1)
    s.finish('Nose • twin pits',sub=2)


def arc(side,t):
    if side<0: return -.689+.037*t+.015*t*t,3.51+.045*t-.014*t*t
    return .945+.059*t,3.305-.007*t-.019*t*t


def dome(r,edge):
    # Ellipsoid over the top 80% of each radius, then a tangent cubic
    # into the temple. The inner root has a shorter fillet than the outside.
    if r<.8:return sqrt(1-r*r)
    t=min(1,(r-.8)/(edge-.8))
    return (1-t)**2*(.6+(1.2-4/3*(edge-.8))*t)


def well(x,z):
    a,b=arc(-1 if x<0 else 1,0);du=x-a;dv=z-b
    if x<0:return ((du+dv)/.219)**2+((du-dv)/.135)**2
    return (du/.158)**2+(dv/.097)**2


def crown(x,y,z):
    left=x<0;dx,dz=(.32,.947) if left else (.78,.625)
    u=abs(x)*146*dz-(z*146-373)*dx
    # Section normal to the tilted local axis, in 146 px/unit pattern space.
    # Give each ear real fore-aft volume instead of tapering the front profile.
    along,deep,rise=(44,49,40.5) if left else (51,46,34)
    a=(u-(44 if left else 3))/along; b=(146*y+2)/deep
    r=sqrt(a*a+b*b)
    outer=smooth((a+.62)/1.38)
    edge=1.2+outer*(.69 if left else .16)
    fillet=3.6*exp(-((a+1.19)/.21)**2-(b/.48)**2)
    # Continue the larger ear's outer fillet into the cranium rather than
    # leaving a second inward scallop below the round top in front view.
    temple=8.8*exp(-((u-108)/30)**2-(b/.91)**2) if left else 0
    rise=(rise*dome(r,edge)+temple-fillet)*smooth((z-2.94)/.28)/146
    x+=(-1 if left else 1)*dx*rise;z+=dz*rise
    # Indent along the tilted concha normal rather than making a black decal.
    if y>-.025:return (x,y,z),1
    r=well(x,z)
    recess=.046*exp(-r**1.38) if left else .046*exp(-1.16*r)-.015*exp(-((r-1.18)/.68)**2)
    recess*=smooth((-y-.025)/.19)
    return (x,y+recess,z),.08+.92*smooth((r-.23)/1.23)


def ears():
    import bpy
    head=next(o for o in D.objects if o.name.startswith('Bun'))
    bpy.context.view_layer.update()
    s=Surface('Ink')
    for side in (-1,1):
        path=[]
        for i in range(13):
            x,z=arc(side,i/6-1)
            hit,co,_,_=head.ray_cast((x,-2,z),(0,1,0))
            if not hit: raise ValueError('Ear outside crown')
            path.append((x,co.y+.005,z))
        stroke(s,path,.042,n=16)
    s.finish('Ears • ink folds')
