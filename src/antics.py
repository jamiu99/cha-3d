"""11–15: sight gags, short-arm courtesy poses and a genuine split mesh."""
from clay import *
import cha,poses,tumble


def inspect():
    cha.set_expression('closed',blink_r=.98,eye_smile=.03,brow_r=.83,brow_tilt_r=.86,brow_height_r=.14,smile=.07,smirk=.23)
    cha.set_pose(head=(11,-4,0),ik_l=dict(target=(-1.076,-1.296,1.53),fingers=(.59,-.08,1),normal=(.71,-1,-.18),roll=1,elbow=(-1.29,-1.15,1.138)),arm_r=(22,11,0))
    lens=group((-.441,-1.517,2.58),label='Optic')
    hoop(Z,.482,.071,'Jet',lens);hoop((0,-.021,0),.416,.022,'Metal',lens)
    # A graphic magnified cornea is sandwiched behind the translucent optic.
    disc((0,.037,0),.43,.055,'Foam',lens)
    ball((-.006,-.006,.01),(.259,.083,.311),'Onyx',parent=lens)
    ball((-.086,-.092,.129),(.065,.018,.067),'Glint',parent=lens)
    ball((.096,-.092,-.046),.026,'Glint',parent=lens)
    ball((0,-.104,0),(.432,.082,.432),'Pane',parent=lens,n=48)
    tube([(.34*sin(t),-.172,.34*cos(t)) for t in [-1.34,-1.2,-1.05,-.88,-.73]],.017,'Glint',lens)
    line((-.218,0,-.423),(-.41,.008,-.802),.081,'Metal',lens)
    line((-.326,0,-.684),(-.538,-.113,-1.182),.088,'Leather',lens)
    ball((-.546,-.116,-1.19),.099,'Lemon',parent=lens)
    for x,z,k,a in [(-1.287,3.71,.89,-24),(-.803,4.024,.64,7)]:
        q=group((x,-.69,z),(0,a,0),A,k)
        tube([(-.18,0,.242),(-.158,0,.462),(.133,0,.476),(.201,0,.218),(.006,0,.13),(0,0,.039)],.058,'Ink',q)
        ball((0,0,-.126),.066,'Ink',parent=q)
    return dict(az=0,pitch=0,dist=7.3)


def salute(level=1,tilt=22,blink=0,cheek=0):
    cha.set_expression('closed',brow_l=.88,brow_r=.88,brow_tilt_l=.865,brow_tilt_r=.86,brow_height_l=.36,brow_height_r=.36,blink_l=blink,blink_r=blink)
    up=sin(pi*level)
    # Give the resting paw room outside the flared hem; fade out before
    # reaching the outer eye so that the contact pose stays unchanged.
    target=(1.274+.008*level**3+.21*(1-level)**3+.337*up+.003*cheek*level**3,
            -.704+.244*(1-level)+.164*level**3,.995+1.259*level)
    cha.set_pose(head=(10*level,tilt,34*level),ik_r=dict(target=target,roll=.47,
                 normal=(0,-1,0),fingers=(sin(3.05-4.03*level),0,cos(3.05-4.03*level)),elbow=(2.254,-1.28,1.57)),
                 ik_l=dict(target=(-1.484,-.46,.995),roll=.43,elbow=(-1.693,-.472,1.332)),tail=(0,-4,-7))
    tumble.act(.114*level,.054*level)
    # Peaked service cap, raised cord and enamel star. Anchored to the head.
    g=group((-.066,-.225,3.517),(-12,-3,0),H,label='Salute')
    ball((0,.049,.207),(.97,.885,.373),'Denim',parent=g,power=.67,n=56)
    ball((0,-.63,-.044),(.837,.717,.087),'Jet',(3,0,0),g,n=56)
    tube([(.942*sin(a),.028-.87*cos(a),.067) for a in polar(60)],.061,'Jet',g,axis=(0,0,1),loop=True)
    tube([(.953*sin(a),.028-.932*cos(a),.064-.052*cos(a)) for a in [-1.015+i*.07 for i in range(30)]],.023,'Lemon',g)
    for side in (-1,1):ball((side*.807,-.469,.072),.063,'Lemon',parent=g)
    spark((0,-.872,.286),.201,'Spring',(0,0,0),g,n=5)
    return dict(az=7,pitch=0)


def thanks(bow=1,wobble=0):
    cha.set_expression('closed',blink_l=1,blink_r=1,eye_smile=.045,blush=.755,smile=.88)
    cha.set_pose(head=(11+12*bow,0,0),root=(24*bow,0,0),tail=(0,9+6*bow,-4),**poses.together())
    for side,r in [(-1,.226),(1,.142)]:
        heart((side*1.617,-1.362,2.742+.167*side+.087*wobble),r*(.81+.19*bow),'Pulse',(0,side*18,-9),W)
    return dict(az=4,pitch=5)


def plead():
    from face import skin,eye_point
    p=cha.set_expression('please',gleam=1,wide=1,blush=.63,look_y=1,brow_height_l=1,brow_height_r=1)
    cha.set_pose(root=(-11,0,0),head=(-20,-5,6),leg_l=(83,-9),leg_r=(83,-9),tail=(0,7,9),**poses.pair(.256,-1.281,1.924,(-.26,0,1),(-1,0,0),(.921,-1.202,1.172)))
    # Dilate the socket and cornea as a unit. Follow the facial surface in Y
    # so the lid rim, catch lights and tear meniscus stay in register.
    for obj in D.objects:
        if not obj.name.startswith(('Eye.','Bun •','Tear film')):continue
        for v in obj.data.vertices:
            x,y,z=v.co
            if y>-.8 or not 2.4<z<3.08:continue
            u,w=eye_point(-1 if x<0 else 1,p);r=sqrt((x-u)**2+(z-w)**2)
            gain=.352*(1-smooth((r-.16)/.166))
            if gain>0:
                X=x+gain*(x-u);Z=z+gain*(z-w)
                v.co=(X,y+skin(X,Z,p)-skin(x,z,p),Z)
        obj.data.update()
    for side in (-1,1):
        x,z=eye_point(side,p);x+=.065;z+=.052
        spark((x,skin(x,z,p)-.05,z),.049,'Glint',parent=H)
    # Keep the menisci, but fit the separate hanging drops to the enlarged
    # eye pose. Trace the evaluated cheek, not the original socket chart.
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    head=next(o for o in D.objects if o.name.startswith('Bun •'))
    cheek=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    film=D.objects['Tear film & drops'].data
    for j,side in enumerate((-1,1)):
        x0,z0=eye_point(side,p)
        def drop(u,v,w):
            x=x0+side*(.178-.023*w)+.057*u*(1-.53*w)
            z=z0-.283+.087*w
            hit,normal,_,_=cheek.ray_cast(V((x,-2,z)),V((0,1,0)))
            return hit+normal*(.048+.041*v*(1-.36*w))
        patch=Surface('Rain');oval(patch,drop,28,18)
        start=j*28*(17+15)
        for v,co in zip(film.vertices[start:start+len(patch.verts)],patch.verts):v.co=co
    film.update()
    tumble.act(.104,.062)
    for side in [-1,1]:
        spark((side*1.482,-.441,2.338+side*.17),.176,'Lemon',(0,4,0));spark((side*1.61,-.364,2.026+side*.17),.078,'Spring')
    return dict(az=8,pitch=41,dist=7.34)


def seam(z):
    path=[(-2,0),(.27,-.092),(.777,.119),(1.072,-.091),(1.454,.163),(1.882,-.106),
          (2.166,.235),(2.472,.232),(2.734,.172),(3.069,-.137),(3.255,.108),(3.376,-.083),(4.16,.151)]
    for (a,x),(b,y) in zip(path,path[1:]):
        if z<=b:return mix(x,y,(z-a)/(b-a))
    return .151


def cracked():
    import bmesh,grasp
    cha.set_expression('closed',jaw_open=.117,mouth_o=1,gleam=.085,wide=.028)
    cha.set_pose(arm_l=(8,-7,6),arm_r=(21,3,3),tail=(0,0,2))
    bpy.context.view_layer.update();grasp.sweep(15)
    deps=bpy.context.evaluated_depsgraph_get()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]
    halves={d:group((d*.196,0,1.97-d*.127),(0,d*8,d*7),W,label='Porcelain half') for d in (-1,1)}
    # Slice the evaluated character in coordinates straightened around the
    # fracture. Retain side walls and cap the newly exposed ceramic interior.
    for ob in objects:
        ev=ob.evaluated_get(deps);me=ev.to_mesh();base=bmesh.new();base.from_mesh(me);base.transform(ev.matrix_world)
        mats=[slot.material for slot in ob.material_slots];ev.to_mesh_clear()
        for v in base.verts:v.co.x-=seam(v.co.z)
        for d in (-1,1):
            if not any(v.co.x*d>0 for v in base.verts):continue
            bm=base.copy();cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
                  plane_co=(0,0,0),plane_no=(1,0,0),clear_inner=d>0,clear_outer=d<0,dist=1e-6)
            edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges:
                caps=bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=False)['geom']
                for f in caps:
                    if isinstance(f,bmesh.types.BMFace):f.material_index=len(mats);f.smooth=False
            for v in bm.verts:v.co.x+=seam(v.co.z);v.co.z-=1.97
            # Return to the source object's coordinates before shading. This
            # keeps the bowl mask and all object-space textures on the shards.
            local=Matrix.Translation((0,0,-1.97))@ev.matrix_world
            bm.transform(local.inverted());bm.normal_update(); meshdata=D.meshes.new(tag('shard'))
            for m in mats+[D.materials['Sidewall']]:meshdata.materials.append(m)
            bm.to_mesh(meshdata);bm.free()
            part=put(link(tag('Bisque'),meshdata,COL),parent=halves[d]);part.matrix_basis=local
            part['source']=ob.name
        base.free()
    for ob in objects:conceal(ob)
    for ob in bpy.context.scene.objects:
        if ob.type=='CURVES':conceal(ob)
    for x,z,r in [(-.185,3.964,.065),(.13,4.236,.108),(.361,4.053,.043),(-.105,.076,.058)]:
        plaque([(-r,0),(r,-.38*r),(.16*r,1.65*r)],r*1.21,'Shell',(x,-.318,z),(14,12,16),W,.011)
    return dict(az=0,pitch=2)

SCENES=[inspect,salute,thanks,plead,cracked]
