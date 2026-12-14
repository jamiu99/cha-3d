"""Two fixed-length plush limbs. The very same sampled arc drives skin, cuff and grip."""
from math import radians,sin,cos,pi,exp
from mathutils import Vector as V,Matrix,Euler
from core import D,Surface,polar,mix,smooth,clamp
import body

LENGTH=.985
MIN_REACH=.5*LENGTH
RINGS=33
SIDES=72
DOME=26


def place(name,pos,q,frame):
    o=D.objects[name];o.location=pos;o.rotation_mode='QUATERNION'
    if q.dot(o.rotation_quaternion)<0:q=-q
    o.rotation_quaternion=q
    if frame is not None:
        for key in ('location','rotation_quaternion'):o.keyframe_insert(data_path=key,frame=frame)


def axes(tip,normal):
    z=V(tip).normalized();x=V(normal).cross(z).normalized()
    if x.length<.01:raise ValueError('Palm normal must not be parallel to fingers')
    return Matrix((x,z.cross(x),z)).transposed().to_quaternion()


def shoulder(side,roll=0.):
    # A bounded forward roll of the shoulder girdle. It never depends on reach.
    if not 0<=roll<=1:raise ValueError('shoulder roll: 0..1')
    p=body.shoulder(side).lerp(V((side*.657,-.627,1.59)),roll)
    # Shoulder travels around the fuller chest, not along a chord through it.
    p.x+=side*.18*sin(pi*roll)
    return p


def arc(start,target,pole,side):
    chord=V(target)-start; dist=chord.length
    aim=chord.normalized() if dist>1e-8 else V((side,0,0))
    d=clamp(dist,MIN_REACH,LENGTH); end=start+d*aim
    bend=V(pole)-start if pole is not None else V((side*.74,0,-1))
    bend-=aim*bend.dot(aim)
    if bend.length<1e-5:bend=aim.orthogonal()
    bend.normalize()
    if d>=LENGTH-1e-7:
        return [start.lerp(end,i/(RINGS-1)) for i in range(RINGS)]
    # sinc(a) = chord / arc length, a = half the central angle.
    lo,hi=0.,pi
    for _ in range(32):
        a=(lo+hi)/2
        if sin(a)*LENGTH>d*a:lo=a
        else:hi=a
    r=LENGTH/(2*a); middle=(start+end)*.5
    angles=[a*(2*i/(RINGS-1)-1) for i in range(RINGS)]
    return [middle+r*(aim*sin(t)+bend*(cos(t)-cos(a))) for t in angles]


def sweep(tag,path,grip,frame):
    """One cage: sleeve root → palm equator → round end. No wrist caps.

    Transport the grip's width direction backwards along the arc. This keeps
    palm roll continuous without kinking the wrist to chase an arbitrary IK
    orientation. The grip frame itself stays exact, including for mounted props.
    """
    s=Surface('Ivory');last=None
    axes_z=[(path[min(i+1,RINGS-1)]-path[max(i-1,0)]).normalized() for i in range(RINGS)]
    tip=axes_z[-1];across=(grip@V((0,0,1))).rotation_difference(tip)@(grip@V((1,0,0)))
    axes_x=[across]
    for i in range(RINGS-1,0,-1):
        axes_x.append(axes_z[i].rotation_difference(axes_z[i-1])@axes_x[-1])
    axes_x.reverse();angles=[(cos(a),sin(a)) for a in polar(SIDES)]
    for i,(p,x,z) in enumerate(zip(path,axes_x,axes_z)):
        t=i/(RINGS-1);y=z.cross(x);full=smooth((t-.572)/.428)
        # A 13.5% swell into the palm, zero slope at both ends, no wrist pinch.
        rx=.222+.030*full;ry=.219+.0295*full
        inner=min(.53+5*t,1)
        row=s.ring((p+inner*(rx*u*x+ry*v*y) for u,v in angles),smooth((t-.36)/.125))
        if last:s.bridge(last,row)
        else:s.face(row)
        last=row
    # Two wide, shallow valleys in the *same* dome. Fade the displacement and
    # soft occlusion out well before the equator, with no change in pile length.
    for j in range(1,DOME+1):
        a=.5*pi*j/(DOME+.38);h=sin(a);r=cos(a)*(1+.12*h*h)
        row=[]
        for u,v in angles:
            w=u*r;fold=exp(-((abs(w)-.333)/.174)**2)*smooth((h-.38)/.51)
            p=path[-1]+rx*w*x+(ry*r*v)*y+(.247*h+.041*w*w*h*h)*tip
            p-=.015*fold*(v*r*y+h*tip)
            k=s.point(p);row.append(k);s.shade[k]=.132*fold
        s.bridge(last,row);last=row
    s.face(last)
    s.finish('Forearm.'+tag,body.GROUP,'CHA',sub=0,frame=frame)


def measure(tag,world=True):
    """Read back actual ring centroids, including the part inside the sleeve."""
    obj=D.objects['Forearm.'+tag];vs=obj.data.vertices
    pts=[sum((vs[i+j].co for j in range(SIDES)),V())/SIDES for i in range(0,RINGS*SIDES,SIDES)]
    if world:pts=[obj.matrix_world@p for p in pts]
    return sum((q-p).length for p,q in zip(pts,pts[1:])),pts


def solve(side,tag,target,*,fingers=None,normal=None,elbow=None,roll=0,point=0,frame=None,tuck=0):
    start=shoulder(side,roll).lerp(socket(side),tuck); path=arc(start,target,elbow,side)
    tip=V(fingers).normalized() if fingers is not None else (path[-1]-path[-2]).normalized()
    if normal is None:normal=(0,-1,0) if abs(tip.y)<.92 else (0,0,1)
    q=axes(tip,normal)
    # Orient along the *chord of the sleeved part*, not towards the wrist.
    rest=body.upper(side,1,0,0)-body.shoulder(side)
    rot=rest.rotation_difference(path[16]-start)
    # The old point argument remains API-compatible; aim with the whole paw.
    from wardrobe import sleeve
    place('Shoulder.'+tag,start,rot,frame);sweep(tag,path,q,frame)
    sleeve(side,tag,path,rot,frame,tuck)
    D.objects['Forearm.'+tag]['cuff_arc']=mix(.527,.853,tuck)
    place('Grip.'+tag,path[-1],q,frame)
    grip=D.objects['Grip.'+tag];miss=(V(target)-path[-1]).length
    grip['miss']=miss;grip['shoulder_roll']=roll;grip['tuck']=tuck
    return grip,miss


def socket(side):
    # Resting shoulder recessed under the broad yoke. The same .985 arc
    # slides out as the animal lifts a paw. No scaling or detached mittens.
    return V((side*.422,.079,1.883))


def fk(side,tag,head,arm,hand,point,frame):
    lift,reach,curl=arm; twist,flex=hand
    active=smooth((abs(lift)+abs(reach)+abs(curl))/36)
    roll=max(.194*active,smooth(reach/77)*.78);start=shoulder(side,roll)
    rot=Euler((0,-side*radians(lift),-side*radians(reach)),'ZXY').to_quaternion()
    axis=rot@V((side*.523,-.398,-.461))
    axis.z+=.006*curl;axis.y-=.005*curl
    d=clamp(.779-.0027*curl+.00155*(abs(lift)+abs(reach)),MIN_REACH,LENGTH)
    target=V((side*1.271,.14,1.389)).lerp(start+axis.normalized()*d,active)
    pole=V((side*1.06,-.11,1.71)).lerp(start+rot@V((side*.68,.012,-.57)),active)
    wrist=rot@Euler((-radians(curl),radians(side*flex),radians(side*twist))).to_quaternion()
    return solve(side,tag,target,elbow=pole,roll=roll,tuck=1-active,fingers=wrist@V((-.085*side,-.48,-.88)),
                 normal=wrist@V((.38*side,-1,0)),point=point,frame=frame)
