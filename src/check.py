"""Non-destructive control and geometry smoke test. Run on a clean cha.blend."""
from pathlib import Path
import sys,bpy,bmesh
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import cha,studio,arms,poses,grasp,look
import numpy as np
from mathutils.bvhtree import BVHTree

s=bpy.context.scene; studio.device()
# The model is procedural. Even an unused packed reference would travel
# with the file, so inspect every datablock, not just visible materials.
assert not bpy.data.libraries and not bpy.data.movieclips
for image in bpy.data.images:
    assert image.source in ('VIEWER','GENERATED') and not image.packed_files and not image.filepath,image.name
print('No linked libraries, file textures or packed images',flush=True)
(ROOT/'renders'/'tmp').mkdir(exist_ok=True,parents=True)
for o in s.objects:
    if o.type!='MESH': continue
    mesh=o.data.copy()
    assert not mesh.validate(verbose=True), o.name
    bpy.data.meshes.remove(mesh)
    bm=bmesh.new(); bm.from_mesh(o.data)
    borders=sum(e.is_boundary for e in bm.edges)
    assert all(len(e.link_faces) in [1,2] for e in bm.edges),o.name
    print(o.name, len(bm.verts),len(bm.faces),'border edges:',borders)
    if o.name=='Hip • seamless feet':
        assert not borders and all(e.is_manifold and e.is_contiguous for e in bm.edges)
    if o.name.startswith('Forearm.'):
        # A closed single skin with the only caps at the shoulder and tip.
        # Checking only manifold edges would not catch a pasted-on thumb.
        assert not borders and len(bm.verts)==(arms.RINGS+arms.DOME)*arms.SIDES
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        bm.verts.ensure_lookup_table();seen=set();stack=[bm.verts[0]]
        while stack:
            v=stack.pop()
            if v in seen:continue
            seen.add(v);stack.extend(e.other_vert(v) for e in v.link_edges)
        assert len(seen)==len(bm.verts) and sum(len(f.verts)!=4 for f in bm.faces)==2
        assert not bpy.data.objects.get('Mitten.'+o.name[-1])
        print(o.name,'single continuous shoulder-to-tip shell OK')
    bm.free()
# Orthographic profiles from evaluated limit surfaces, not design radii,
# object bounding boxes, camera perspective or the fur's alpha threshold.
from mathutils import Vector


def profile(ob):
    obj=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=obj.data
    co=np.empty(3*len(me.vertices),dtype='f');me.vertices.foreach_get('co',co)
    m=np.array(obj.matrix_world);xyz=np.einsum('vi,ji->vj',co.reshape(-1,3),m[:3,:3])+m[:3,3]
    idx=np.empty(2*len(me.edges),dtype=np.int32);me.edges.foreach_get('vertices',idx)
    a,b=idx.reshape(-1,2).T
    def cut(z):
        crossing=(xyz[a,2]<z)!=(xyz[b,2]<z)
        p=xyz[a[crossing]];v=xyz[b[crossing]]-p
        return p[:,:2]+v[:,:2]*((z-p[:,2])/v[:,2])[:,None]
    return xyz,cut


def standing_shape():
    # +X in the front plate and +Y in the profile plate. Exclude the separate
    # nose, tail, feet below the equator, arms, sleeves and decorative seams.
    head,_=profile(next(o for o in s.objects if o.name.startswith('Bun •')))
    knit,shirt=profile(s.objects['Mint • crewneck']);skin,belly=profile(s.objects['Hip • seamless feet'])
    size=lambda xyz:np.ptp(xyz[:,:2],axis=0)
    hem_z=knit[:,2].min();hem=knit[knit[:,2]<=hem_z+.12]
    trunk=np.concatenate((knit,skin[skin[:,2]>hem_z-.06]))
    w,d=size(trunk)/size(head);white=size(belly(hem_z-.024))/size(hem)
    front=-knit[:,1].min();neck=-shirt(1.71)[:,1].min();face=-head[:,1].min()
    print('Head / body X,Y spans',size(head),size(trunk),flush=True)
    print(f'Frontal width {w:.5f}, profile depth {d:.5f}; belly front {front:.5f}, neck {neck:.5f}, face {face:.5f}',flush=True)
    print('Hem / white X,Y at',round(hem_z-.024,5),size(hem),size(belly(hem_z-.024)),'retained',white,flush=True)
    # Bell silhouette in frontal and lateral sections.
    # The visible side hem is cropped by the tail; depth is the whole bell.
    assert .85<=w<=.89 and .78<=d<=.85,(w,d)
    assert white[0]>.94 and white[1]>.88,white
    assert .14<front-neck<.26 and .14<face-front<.26,(front,neck,face)
    assert 1.58<head[:,2].min()<1.65 and 3.6<head[:,2].max()<3.71
    # Broad shoulders, then only a slight bow over a sloping straight chord.
    for deg in (0,43,90,142):
        a=np.radians(deg);axis=np.array([np.cos(a),np.sin(a)])
        def extent(z):
            p=shirt(z)@axis;return np.array([-p.min(),p.max()])
        bulge=extent(1.19)-.5*(extent(.79)+extent(1.59))
        spread=extent(1.69)/extent(.8)
        print('Bell chord bow / shoulder fraction',deg,bulge,spread,flush=True)
        assert np.all((bulge>-.035)&(bulge<.062)) and np.all((spread>.74)&(spread<.88)),(deg,bulge,spread)
    widest=knit[np.argmax(knit[:,0]),2];thickest=knit[np.argmin(knit[:,1]),2]
    assert hem_z<=min(widest,thickest) and max(widest,thickest)<1.045
    floor=skin[:,2].min();mid=skin[abs(skin[:,0])<.018,2].min()
    lateral=skin[abs(abs(skin[:,0])-.403)<.012,2].min()
    print(f'Belly: floor {floor:.5f}, underside {mid:.5f}, between feet drop {lateral-mid:.5f}',flush=True)
    assert .11<mid-floor<.17 and .005<lateral-mid<.075,(mid,floor,lateral)
    # The entire proximal cap must sit inside the hip. Check the mounted
    # brush, not a free tail drawn in front of the seat on the back plate.
    tail=s.objects['Brush • two bands'];hip=s.objects['Hip • seamless feet']
    dg=bpy.context.evaluated_depsgraph_get();seat=BVHTree.FromObject(hip,dg)
    xform=hip.matrix_world.inverted()@tail.matrix_world
    root=[xform@v.co for v in tail.data.vertices[:168]]
    depth=[]
    for point in root:
        close,n,_,dist=seat.find_nearest(point)
        assert (point-close).dot(n)<0,'exposed tail cap'
        depth.append(dist)
    thick=np.ptp([v.co.z for v in tail.data.vertices[9*168:10*168]])
    assert min(depth)>.1 and thick>.6,(depth,thick)
    print('Tail cap inside hip by',min(depth),'root section height',thick,flush=True)
    # Mark the rolled hem in bind space. The front edge moves upward on a
    # seated or kneeling belly; it is the very same set of faces after posing.
    tee=s.objects['Mint • crewneck'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    return frozenset(f.index for f in tee.data.polygons if f.center.z<.79)


def lower_body(label):
    # Hip and knit have the same object basis. The inner return of the hem
    # intentionally tucks into the body. No foot may come through the panel.
    dg=bpy.context.evaluated_depsgraph_get()
    hip=s.objects['Hip • seamless feet'];tee=s.objects['Mint • crewneck']
    assert hip.matrix_world==tee.matrix_world
    tree=BVHTree.FromObject(hip,dg);mesh=hip.evaluated_get(dg).data
    for a,b in tree.overlap(tree):
        if a<b:assert not set(mesh.polygons[a].vertices).isdisjoint(mesh.polygons[b].vertices),(label,'hip self-cross',a,b)
    for _,j in tree.overlap(BVHTree.FromObject(tee,dg)):
        assert j in hem_faces,(label,'through shirt',j)
    for tag in 'lr':
        sleeve=s.objects['Sleeve.'+tag];arm=s.objects['Forearm.'+tag]
        transform=sleeve.matrix_world.inverted()@arm.matrix_world
        cage=BVHTree.FromPolygons([transform@v.co for v in arm.data.vertices],
                                 [poly.vertices[:] for poly in arm.data.polygons])
        assert not cage.overlap(BVHTree.FromObject(sleeve,dg)),(label,tag,'through sleeve')
        # Sample the three inner facing rows against the actual bent arm.
        gaps=[]
        for v in sleeve.data.vertices[15*64:18*64]:
            near,n,_,d=cage.find_nearest(v.co)
            assert (v.co-near).dot(n)>0,(label,tag,'inverted cuff')
            gaps.append(d)
        print('Facing gap',label,tag,min(gaps),max(gaps),flush=True)
        assert max(gaps)<.012,(label,tag,'loose cuff',max(gaps))
    print(label,'seat, legs and sleeves clear',flush=True)


def held_clear(i,collection):
    # The hands can be clear while the middle of a large prop cuts the shirt.
    dg=bpy.context.evaluated_depsgraph_get();tee=s.objects['Mint • crewneck']
    knit=BVHTree.FromObject(tee,dg);inv=tee.matrix_world.inverted()
    kinds={'Pulse'} if i==18 else {'Melon','Pith','Leaf'}
    checked=set()
    for ob in collection.objects:
        if ob.type!='MESH' or ob.active_material.name not in kinds:continue
        ev=ob.evaluated_get(dg);m=inv@ev.matrix_world
        prop=BVHTree.FromPolygons([m@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
        assert not prop.overlap(knit),(i,ob.name,'held prop through shirt')
        checked.add(ob.active_material.name)
    assert checked==kinds,(i,checked)
    print('Held prop clear of jersey',i,flush=True)


def lengths(label,reference):
    bpy.context.view_layer.update(); values={}
    for tag in 'lr':
        length,points=arms.measure(tag);values[tag]=length
        delta=length/reference.get(tag,arms.LENGTH)-1
        print(f'{label:20s} {tag} {length:.6f}  {delta:+.3%}',flush=True)
        assert abs(delta)<=.05,(label,tag,length)
        # No narrow wrist, cap discontinuity or isolated lobe between cuff
        # and grip. These are live mesh radii, not parameter values.
        skin=bpy.data.objects['Forearm.'+tag]
        sizes=[]
        # Shot 10 alone flexes the sleeveless biceps. Inspect its peak and
        # transition separately; the hand and every centreline check still run.
        flex=label=='sticker 10'
        if flex:
            for j in range(6,21):
                section=skin.data.vertices[j*arms.SIDES:(j+1)*arms.SIDES]
                rad=[(skin.matrix_world@v.co-points[j]).length for v in section]
                assert min(rad)>.218 and max(rad)<.466,(label,tag,'biceps',j)
                if j==10:assert .38<min(rad)<.39
        for j in range(21 if flex else 14,arms.RINGS):
            section=skin.data.vertices[j*arms.SIDES:(j+1)*arms.SIDES]
            radii=[(skin.matrix_world@v.co-points[j]).length for v in section]
            assert min(radii)>.218 and max(radii)<.253,(label,tag,j)
            if sizes:assert all(-1e-5<b-a<.0035 for a,b in zip(sizes[-1],radii)),(label,tag,'wrist',j)
            sizes.append(radii)
        if flex:
            assert min(sizes[-1])>.248 and max(sizes[-1])<.253,(label,tag,'round paws')
        else:
            assert all(1.12<b/a<1.15 for a,b in zip(sizes[0],sizes[-1])),(label,tag,'swell')
        assert max((skin.matrix_world@v.co-points[-1]).length for v in skin.data.vertices[arms.RINGS*arms.SIDES:])<.269,(label,tag,'tip')
        for name,end in [('Shoulder.',points[0]),('Grip.',points[-1])]:
            assert (bpy.data.objects[name+tag].matrix_world.translation-end).length<1e-4,(name,tag,label)
    return values

def quiet(mat):
    return bpy.data.materials[mat].node_tree.nodes['Quiet'].inputs[1].default_value

assert s.objects['CHA']['Vinyl'], 'Expected the saved B look'
assert quiet('Petal')==quiet('Corneal catch')==1
# Hidden FX are pruned by the depsgraph. Exercise both switches with
# the sparkle in view, then return to the neutral face before measuring.
cha.set_expression('laugh')
for key in ['A','B']:
    look.set_look(key)
    for o in s.objects:
        if o.type=='CURVES' or o.name.startswith(('Ears • ink','Coverstitch')):
            assert o.hide_render==(key=='B'),o.name
    for mat in ('Ivory','Ivory · paws','Jersey','Rib','Petal','Onyx','Corneal catch','Rhinarium','Nares','Band','Sparkle'):
        nodes=bpy.data.materials[mat].node_tree.nodes
        switch=next(n for n in nodes if n.type=='MIX_SHADER')
        if mat in ('Petal','Corneal catch'):
            assert switch.inputs[0].links[0].from_node==nodes['Quiet']
            switch=nodes['Quiet']
        assert switch.inputs[0].default_value==int(key=='B'),(mat,key,switch.inputs[0].default_value)
    print('Native look',key,'OK',flush=True)
for name in ('laugh','squeeze','omg','bawl','stars','please','angry','default'):
    cha.set_expression(name)
    if name in ('laugh','omg','bawl','stars'):assert quiet('Petal')==0,name
    if name in ('please','stars','laugh'):assert quiet('Corneal catch')==0,name
    if name in ('default','angry'):assert quiet('Corneal catch')==quiet('Petal')==1,name
    assert s.objects['FX • twinkle'].hide_render==(name not in ('laugh','squeeze'))
    print('Expression',name,'vinyl white / quiet',quiet('Petal'),quiet('Corneal catch'),flush=True)
cha.set_pose();rest=lengths('rest',{})
hem_faces=standing_shape();lower_body('rest');grasp.sweep(0)
for number,(name,az,pitch,expression,pose) in enumerate(poses.TESTS,1):
    cha.set_expression(**expression)
    misses=cha.set_pose(**pose);lengths(name,rest)
    assert max(misses.values())<.0001,(name,misses)
    lower_body(name);grasp.sweep(number)
    if name=='together':assert 0<=grasp.clearance('l','Forearm.r')<=.024
    if name=='cheeks':assert all(0<=grasp.clearance(t,'Bun')<=.024 for t in 'lr')
# Exercise inverse transforms while the actor is translated and lying down.
cha.set_expression()
cha.set_pose(root=(4,-90,8),position=(.37,-.2,1.6)); bpy.context.view_layer.update()
origin=bpy.data.objects['Shoulder.r'].matrix_world.translation.copy()
far=origin+Vector((3.,-1.46,2.1));fingers=Vector((1,0,.2)).normalized()
g,miss=cha.put_hand('r',far,fingers=fingers,normal=(0,-1,0))
assert abs(miss-((far-origin).length-arms.LENGTH))<1e-5
assert (g.matrix_world.translation-origin-arms.LENGTH*(far-origin).normalized()).length<1e-5
lengths('outside sphere',rest)
misses=cha.set_pose(ik_l=(-4,-1,2));assert misses['l']>2
lengths('outside local',rest)
cha.set_pose(root=(4,-90,8),position=(.37,-.2,1.6))
target=origin+Vector((.21,-.76,.071))
g,miss=cha.put_hand('r',target,fingers=fingers,normal=(0,-1,0));assert miss<1e-5,(miss,origin,g.matrix_world.translation,target)
assert (g.matrix_world.translation-target).length < 1e-5
assert (g.matrix_world.to_3x3().col[2]-fingers).length < 1e-5
probe=bpy.data.objects.new('Anchor check',None); s.collection.objects.link(probe)
cha.attach_prop('r',probe); bpy.context.view_layer.update()
assert (probe.matrix_world.translation-target-Vector((0,-.19,0))).length < 1e-5
bpy.data.objects.remove(probe,do_unlink=True); cha.set_pose()
print('World target, palm basis and prop offset OK')
if '--' in sys.argv and 'arms' in sys.argv:sys.exit(0)
if '--' in sys.argv and 'stickers' in sys.argv:
    import shoot,clay,grasp,fitting
    import edition
    edition.select();clay.materials()
    for i in range(1,21):
        shoot.reset();shoot.stage(i)();lengths(f'sticker {i:02d}',rest)
        for tag in 'lr':assert s.objects['Grip.'+tag]['miss']<.0001,(i,tag,'unreachable')
        if i in (1,2,13,14,18):lower_body(f'acting {i:02d}')
        if i in (1,2,18):held_clear(i,bpy.data.collections[clay.COL])
        if i==9:
            front=next(ob for ob in bpy.data.collections[clay.COL].objects if ob.type=='MESH' and ob.active_material.name=='Ice')
            plane=min((front.matrix_world@v.co).y for v in front.data.vertices)
            for tag in 'lr':
                paw=bpy.data.objects['Forearm.'+tag]
                gap=min((paw.matrix_world@v.co).y for v in paw.data.vertices)-plane
                print('Ice front clearance',tag,round(gap,5),flush=True)
                assert gap>.036
        grasp.verify(i);fitting.check(i)
    shoot.reset();look.set_look('B');cha.set_expression();cha.set_pose()
for f,t in enumerate((0,.5,1,.5,0),1):
    if f==4: cha.set_expression('squeeze',sweat=1,frame=f)
    else: cha.set_expression('closed',blink_r=t,eye_smile=1,jaw_open=.78*t,smile=.36+.64*t,tongue=.76*t,blush=.39*t,frame=f)
    cha.set_pose(head=(4*t,-7*t,12*t),arm_l=(48*t,21*t,18*t),arm_r=(3*t,37*t,29*t),
                 hand_l=(22*t,-9*t),leg_r=(30*t,6*t),tail=(0,9*t,-5*t),frame=f)
for f in range(1,6):
    s.frame_set(f); bpy.context.view_layer.update()
    visible={o.name for o in s.objects if o.name.startswith('FX •') and not o.hide_render}
    assert visible==({'FX • squeeze','FX • sweat'} if f==4 else set()),(f,visible)
    groom=next(ng for ng in bpy.data.node_groups if ng.name.startswith('Nap / Bun'))
    assert abs(groom.nodes['lid_r'].outputs[0].default_value-(0,.85,1,0,0)[f-1])<.02
    if f in (1,3,5):assert quiet('Petal')==quiet('Corneal catch')==int(f!=3),f
    if f in (2,4):assert 0<quiet('Petal')<1 and 0<quiet('Corneal catch')<1,f
    print('Frame',f,'switches and eyelid pile OK',quiet('Petal'),quiet('Corneal catch'))
    for key in bpy.data.shape_keys:
        assert abs(key.key_blocks[f].value-1)<.0001
        assert abs(sum(k.value for k in list(key.key_blocks)[1:])-1)<.0001
    studio.camera(0,4.6,1.92,-.375,2.1)
    studio.render(ROOT/'renders'/'tmp'/f'key-{f}.png',480,n=16)
print('Sampled keys OK:', len(bpy.data.shape_keys))
