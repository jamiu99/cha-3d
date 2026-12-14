"""04 / 16. One sewn daypack in jersey coordinates, open or buttoned.
Every part is carried by the same belly field as its two shoulder loops.
"""
from math import pi, sin, cos, sqrt, degrees
from mathutils import Vector as V
from core import D, Surface, polar, mix, smooth, signed
from clay import shape, tube, ball, box
import tumble, wardrobe, body
import bpy
from mathutils.bvhtree import BVHTree

BAND=20
STEPS=108
CIRC=112
TAIL='Brush • two bands'


def wear(ob):
    ob['strap']=True
    return ob


def path(u):
    # An unclamped cubic B-spline on the shirt chart. No polyline joints.
    controls=[(2.94,1.24),(2.59,1.464),(2.32,1.608),(1.887,1.688),
              (1.456,1.721),(1.01,1.666),(.681,1.526),(.684,1.316),
              (.937,1.045),(1.324,.955),(1.836,.977),(2.294,1.049),
              (2.638,1.117),(2.98,1.168)]
    t=u*(len(controls)-3);j=min(len(controls)-4,max(0,int(t)));t-=j
    weights=((1-t)**3,4-6*t*t+3*t**3,1+3*t+3*t*t-3*t**3,t**3)
    return sum((V(p)*k for p,k in zip(controls[j:j+4],weights)),V((0,0)))/6


def frame(a,h):
    def p(t,z):return V(wardrobe.chest(t,z,0))
    x=(p(a+.001,h)-p(a-.001,h))*500
    z=(p(a,h+.001)-p(a,h-.001))*500
    return p(a,h),x,z,x.cross(z).normalized()


def webbing(side):
    # True wrapped ribbon, with a narrow woven selvedge on each side. Sample
    # both edges on the fabric, not a flat plane tangent to a single point.
    s=Surface('Mango','Lemon');prev=None
    for j in range(STEPS+1):
        u=j/STEPS;a,h=path(u);da,dh=path(u+.001)-path(u-.001)
        _,x,z,n=frame(a,h);across=n.cross(x*da+z*dh).normalized()
        det=x.cross(z).length;dt=across.cross(z).dot(n)/det;dz=x.cross(across).dot(n)/det
        row=[]
        for t in polar(BAND):
            w=.105*signed(sin(t),.72);depth=.032-.022*signed(cos(t),.63)
            p,_,_,normal=frame(a+w*dt,h+w*dz)
            p+=normal*depth;p.x*=side;row.append(s.point(p))
        if prev:
            for k in range(BAND):
                l=(k+1)%BAND
                s.face((prev[k],prev[l],row[l],row[k]),int(k in (6,13)))
        else:s.face(row)
        prev=row
    s.face(row);ribbon=wear(shape(s));ribbon['loop_side']=side


def back(x,z):
    # Invert the back half of the curved knit at fixed height. Flatten the
    # inside face of the padding against it rather than offsetting a box.
    t=pi-x;h=z
    for _ in range(6):
        u,y,w=wardrobe.chest(t,h,0)
        t+=(u-x)/max(.45,-cos(t));h+=z-w
    return wardrobe.chest(t,h,0)[1]


def mouth(t,r=0,loaded=True):
    if loaded:return (.758+r)*sin(t),1.657-(.733+r)*cos(t),1.795+.103*cos(t)
    # With the gusset folded in, the front panel stays against the upper
    # back. Only a full watermelon pushes the rear panel away from it.
    return (.758+r)*sin(t),1.048-(.361+r)*cos(t),1.821+.012*cos(t)


def shell(loaded):
    # A single, thick, turned shell. Gold/marmalade are face sets, never
    # two almost coincident copies of a box. The far rim returns inside.
    s=Surface('Lemon','Mango','Honey');prev=None
    def add(fn,mat=0):
        nonlocal prev
        row=s.ring(fn(t) for t in polar(CIRC))
        if prev:s.bridge(prev,row,mat)
        else:s.face(row,mat)
        prev=row
    def panel(a,f,inset):
        # Superellipse transitioning to a round rolled opening. Broad flat
        # rear inset, compressed against the shirt over the entire contact bed.
        u=sin(a);v=cos(a);x=(.783-inset)*signed(u,.501)
        q=.5*(1-signed(v,.503));z=f+(.145*q)*smooth((1.434-f)/.412)
        seat=back(x,min(z,1.504 if loaded else 1.731))+.009+inset
        outside=2.068+.135*smooth((f-1.11)/.44) if loaded else 1.458-.108*(f-1.01)
        y=mix(seat,outside-inset,smooth((q-.094)/.906))
        k=smooth((f-1.47)/.325) if loaded else smooth((f-1.68)/.115)
        edge=mouth(a,-inset,loaded)
        return mix(x,edge[0],k),mix(y,edge[1],k),z+k*(edge[2]-1.795)
    for f,w in [(.944,.182),(.958,.092),(.986,.038),(1.027,.009),(1.066,0),
                (1.11,0),(1.159,0),(1.23,0),(1.32,0),(1.412,0),(1.46,0),
                (1.517,0),(1.573,0),(1.63,0),(1.693,0),(1.746,0),(1.786,0)]:
        add(lambda a:panel(a,f,w),1 if f<1.16 else 0)
    for rad,h in [(.008,-.008),(.012,.024),(-.008,.044),(-.05,.045),(-.073,.026),(-.078,-.01)]:
        add(lambda a:(*mouth(a,rad,loaded)[:2],mouth(a,0,loaded)[2]+h),1)
    for f in [1.747,1.675,1.544,1.412,1.28,1.19,1.14,1.109]:
        add(lambda a:panel(a,f,.084),2)
    s.face(prev,2);ob=wear(shape(s));ob['pack_shell']=True


def melon():
    # Wavy meridians are built into the fruit's topology, not loose rods.
    s=Surface('Lime','Leaf');prev=None
    for i in range(1,53):
        a=pi*(i/53-.5)
        def point(t):
            v=t+.067*sin(6*a+2*t)+.034*sin(15*a+4*t)+.29*a
            # Cradle the hidden hemisphere inside the lining. The top sits
            # just above the rolled lip, which slopes towards the hinge.
            return (.673*cos(a)*sin(v),1.657-.106*max(0,-sin(a))**1.5-.642*cos(a)*cos(v),
                    1.826+(.703 if a>=0 else .537)*sin(a))
        row=s.ring(point(t) for t in polar(144))
        if prev:
            for j in range(144):
                k=(j+1)%144;s.face((prev[j],prev[k],row[k],row[j]),int(j%16<5))
        else:s.face(row)
        prev=row
    s.face(row);wear(shape(s))['stowed']=True


def lid(opened):
    # Padded lid on the outside hinge. With the fruit inside, let the flap
    # turn down over the rear wall instead of projecting beyond the melon.
    s=Surface('Mango','Lemon');prev=None
    if opened:
        def sew_end(row):
            # A single n-gon would span the curved hinge like a chord and
            # its subdivided centre would poke through the fruit.
            for k in range(-12,12):
                s.face(list(dict.fromkeys(row[v%48] for v in (k,k+1,23-k,24-k))))
        for j in range(25):
            u=j/24
            def fold(t):
                w=signed(sin(t),.55);pad=.045*signed(cos(t),.68)
                a=u*2.364
                return ((.56-.049*u**4)*w,
                        2.362+(.218+pad)*sin(a)-.204*w*w-.253*u**2,
                        1.527+(.218+pad)*cos(a)-.093*u+.067*w*w)
            row=s.ring(fold(t) for t in polar(48))
            if prev:s.bridge(prev,row,int(j>21))
            else:sew_end(row)
            prev=row
        sew_end(row)
    else:
        for j,(rad,z) in enumerate([(.67,-.014),(.753,-.023),(.803,.012),(.79,.105),
                                    (.686,.164),(.476,.196),(.188,.208),(.062,.211)]):
            row=s.ring((rad*sin(a),1.048-.483*rad*cos(a),1.821+z+.016*rad*cos(a)) for a in polar(80))
            if prev:s.bridge(prev,row,int(j<3))
            else:s.face(row)
            prev=row
        wear(tube([(.172*cos(a),1.095+.135*cos(a),1.981+.219*sin(a))
                   for a in [pi*k/20 for k in range(21)]],.045,'Honey',axis=(1,-1,0)))
        s.face(row)
    wear(shape(s))['pack_flap']=True


def pocket(side,loaded):
    y=1.476 if loaded else .977
    depth=1 if loaded else .622
    # One bellows with a contrasting bound edge; a small tab with a snap.
    s=Surface('Mango','Lemon');prev=None
    for j,(width,height,x) in enumerate([(.318,.177,.612),(.358,.224,.782),(.36,.231,.868),(.322,.199,.905),(.287,.168,.912),(.215,.119,.923)]):
        row=s.ring((side*x,y+depth*width*signed(sin(t),.475),1.38+height*signed(cos(t),.475)) for t in polar(56))
        if prev:s.bridge(prev,row,int(j>3))
        else:s.face(row)
        prev=row
    s.face(row,1);wear(shape(s))
    wear(box((side*.921,y+.001,1.514),(.063,.128,.198),'Honey',.028))
    wear(ball((side*.948,y+.001,1.47),(.024,.034,.034),'Lemon',n=20))


def pack(fruit=False):
    # Pitched head stays forward of the load. Both shoulders move as a unit
    # with their respective sleeve, arm and grip; never scale a limb.
    D.objects['Head'].location+=V((0,-.313,.221) if fruit else (0,-.383,.178))
    for side,tag in body.SIDES:
        delta=V((side*.34,0,-.185))
        for name in ['Shoulder.','Grip.']:D.objects[name+tag].location+=delta
        skin=D.objects['Forearm.'+tag].data
        tumble.put(skin,tumble.coords(skin)+tuple(delta))
        # The arm must clear the ribbon, but the fabric still has to be
        # sewn to the jersey. Extend only the hidden underarm allowance.
        pivot=D.objects['Shoulder.'+tag];rotation=pivot.rotation_quaternion
        origin=body.shoulder(side)
        sleeve=D.objects['Sleeve.'+tag].data
        for v in sleeve.vertices[:3*64]:
            p=pivot.location+rotation@(v.co-origin)
            amount=(.183,.141,.042)[v.index//64]*smooth((1.587-p.z)/.098)
            v.co+=rotation.inverted()@V((-side*amount,0,0))
        sleeve.update();webbing(side)
    shell(fruit);lid(fruit);pocket(-1,fruit);pocket(1,fruit)
    if fruit:melon()


def flying_tail(beat):
    # Sweep the very same brush, including its two original black face sets,
    # out from below the load. Keep the wide flank towards the side camera.
    mesh=D.objects[TAIL].data;xyz=tumble.coords(mesh);tumble._original[TAIL]=xyz.copy()
    x,y,z=xyz.T;dy=y-(body.TAIL_ROOT[1]-.068)
    r=(-.93*x+.356*dy)/.969788;w=(.373*x+.9*dy)/.969788
    x[:]=-.334*r+.943*w;y[:]=body.TAIL_ROOT[1]-.068+.943*r+.334*w
    z[:]+=[-.149*smooth(v/.75)+(.444+.06*beat)*smooth((v-1.052)/1.207) for v in r]
    tumble.put(mesh,xyz)


def check(i,strict=True):
    """Read bag contact from evaluated surfaces, after torso follow and squash."""
    dg=bpy.context.evaluated_depsgraph_get();tee=D.objects[tumble.TEE]
    knit=BVHTree.FromObject(tee,dg);world=tee.matrix_world
    shell,=[o for o in D.objects if o.get('pack_shell')]
    loops=[o for o in D.objects if o.get('loop_side')];assert len(loops)==2
    def distance(tree,p):
        # Project a pattern sample to the sewn limit surface, then find the
        # corresponding point on the real jersey. Distances in world units.
        q=tree.find_nearest(p)[0];r=knit.find_nearest(q)[0]
        return (world.to_3x3()@(q-r)).length
    pad=BVHTree.FromObject(shell,dg)
    bed=[distance(pad,shell.data.vertices[j*CIRC+k%CIRC].co) for j in range(4,10 if i==4 else 14) for k in range(-10,11)]
    print(f'Bag {i:02d} bed {len(bed)} samples: {min(bed):.5f} .. {max(bed):.5f}',flush=True)
    if strict:assert max(bed)<.025 and min(bed)<.012,(i,'back contact',max(bed))
    if i==16:
        # Check the *whole* silhouette as well as the contact bed. A deep,
        # cantilevered bag can pass the gap tests despite looking horizontal.
        flap,=[o for o in D.objects if o.get('pack_flap')]
        points=[v.co for part in (shell,flap) for v in part.evaluated_get(dg).data.vertices]
        depth=max(p.y for p in points)-min(p.y for p in points)
        height=max(p.z for p in points)-min(p.z for p in points)
        low,high=[pad.find_nearest(shell.data.vertices[j*CIRC].co)[0] for j in (4,13)]
        print(f'Upright pack height {height:.4f} depth {depth:.4f} back span {high.z-low.z:.4f}',flush=True)
        if strict:
            assert high.z-low.z>.54 and depth<.92*height,(i,'pack profile',height,depth)
            assert pad.overlap(BVHTree.FromObject(flap,dg)),'detached lid'
    if i==4:
        fruit,=[o for o in D.objects if o.get('stowed')]
        rind=BVHTree.FromObject(fruit,dg);hits=pad.overlap(rind)
        lip=min(rind.find_nearest(v.co)[3] for v in shell.data.vertices[19*CIRC:23*CIRC])
        cover,=[o for o in D.objects if o.get('pack_flap')]
        flap=BVHTree.FromObject(cover,dg);cross=flap.overlap(rind)
        print(f'Packed melon: rim {lip:.5f}; intersections shell {len(hits)}, flap {len(cross)}',flush=True)
        if strict:
            assert not hits and not cross and lip<.025,('melon fit',len(hits),len(cross),lip)
            assert pad.overlap(flap),'detached flap'
    for _,tag in body.SIDES:
        sleeve=D.objects['Sleeve.'+tag].evaluated_get(dg)
        local=world.inverted()@sleeve.matrix_world
        surface=BVHTree.FromPolygons([local@v.co for v in sleeve.data.vertices],
                                    [f.vertices[:] for f in sleeve.data.polygons])
        seams=len(surface.overlap(knit))
        print('Underarm seam',tag,seams,flush=True)
        if strict:assert seams,(i,tag,'detached sleeve')
    for o in loops:
        assert o.matrix_world==shell.matrix_world==world
        sewn=BVHTree.FromObject(o,dg);gap=[];track=[];width=[];ends=[]
        for j in range(STEPS+1):
            row=[v.co for v in o.data.vertices[j*BAND:(j+1)*BAND]]
            track.append(world@(sum(row,V())/BAND))
            width.append((world.to_3x3()@(row[5]-row[15])).length)
            gap.extend(distance(sewn,row[k]) for k in (-3,0,3))
            if j in (0,STEPS):ends.append(min(pad.find_nearest(v)[3] for v in row))
        edges=[b-a for a,b in zip(track,track[1:])]
        angles=[a.angle(b) for a,b in zip(edges,edges[1:])]
        curvature=[2*sin(.5*t)/(.5*(a.length+b.length)) for t,a,b in zip(angles,edges,edges[1:])]
        turn=degrees(max(angles));radius=1/max(curvature)
        print(f'Strap {o["loop_side"]:+d} {len(gap)} samples: {min(gap):.5f} .. {max(gap):.5f}; width {min(width):.4f}; turn {turn:.3f} deg; min radius {radius:.4f}; ends',ends,flush=True)
        if strict:
            assert max(gap)<.031 and min(width)>.175,(i,'harness fit')
            assert turn<12 and radius>.137,(i,'kink',turn,radius)
            assert max(ends)<.025 and sewn.overlap(pad),(i,'loose strap',ends)
