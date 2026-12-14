"""Hard-surface checks for objects carried against the new belly.

Paw contacts are checked separately by grasp. Wearables are tested against
the torso, not against their own attachments, e.g. the base of the tail
emerges through the seat of the shorts, and the cap embraces the head.
"""
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from core import D
from clay import COL
from tumble import TEE,HIP

FRUIT={'Leaf','Melon','Pith'}
PACK={'Lemon','Mango','Honey','Leather','Tan','Lime','Leaf'}
CARRY={1:FRUIT,2:FRUIT,3:FRUIT,4:PACK,8:{'Linen','Duvet','Piping','Seafoam'},
       10:{'Gym knit','Piping','Snow'},11:{'Leather','Jet','Metal','Pane'},16:PACK,
       17:{'Lilac','Titanium','Metal'},18:{'Pulse'},19:{'Metal','Jet','Titanium','Denim','Abyss'}}


def drops(strict):
    # The two drops are disjoint shells in the tear-film mesh; skip the
    # menisci, which intentionally hug the lower eyelids.
    dg=bpy.context.evaluated_depsgraph_get()
    bun=next(o for o in D.objects if o.name.startswith('Bun •'))
    tree=BVHTree.FromObject(bun,dg)
    film=D.objects['Tear film & drops'].evaluated_get(dg)
    assert film.matrix_world==bun.matrix_world
    for side in (-1,1):
        points=[v.co for v in film.data.vertices if side*v.co.x>0 and v.co.z<2.55]
        gaps=[]
        for p in points:
            q,n,_,d=tree.find_nearest(p)
            gaps.append(d if n.dot(p-q)>0 else -d)
        print(f'Cheek drop {side:+d}: {len(points)} samples; clearance {min(gaps):.5f} .. {max(gaps):.5f}',flush=True)
        if strict:assert len(points)>1000 and 0<min(gaps)<.015,(side,min(gaps))


def check(i,strict=True):
    if i==14:drops(strict)
    if i not in CARRY:return
    dg=bpy.context.evaluated_depsgraph_get();parts=[]
    for o in D.collections[COL].objects:
        if o.type!='MESH' or o.hide_render or o.active_material.name not in CARRY[i]:continue
        ev=o.evaluated_get(dg)
        parts.append((o,ev.matrix_world.copy(),ev.data))
    assert parts,i
    tests=[HIP] if i==10 else [TEE,HIP]
    if i in (4,8,16,17,18):tests.append(next(o.name for o in D.objects if o.name.startswith('Bun •')))
    if i in (4,16):tests.extend(['Brush • two bands','Sleeve.l','Sleeve.r'])
    hits=[]
    for name in tests:
        obj=D.objects[name];ob=obj.evaluated_get(dg);inv=ob.matrix_world.inverted()
        lo,hi=ob.bound_box[0],ob.bound_box[6];tree=None
        for part,m,mesh in parts:
            local=inv@m
            corners=[local@Vector(c) for c in part.evaluated_get(dg).bound_box]
            if any(min(c[j] for c in corners)>hi[j] or max(c[j] for c in corners)<lo[j] for j in range(3)):continue
            if tree is None:tree=BVHTree.FromObject(obj,dg)
            surface=BVHTree.FromPolygons([local@v.co for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
            n=len(tree.overlap(surface))
            if n:hits.append((name,part.name,n))
    if hits:
        print('Clash',i,hits,flush=True)
        if strict:raise AssertionError((i,hits))
    else:print(f'Costume fit {i:02d} clear',flush=True)
    if i==2:
        bun=next(o for o in D.objects if o.name.startswith('Bun •'))
        head=BVHTree.FromObject(bun,dg)
        temples=[o for o in D.collections[COL].objects if o.get('temple')]
        assert len(temples)==2
        for bar in temples:
            assert bar.matrix_world==bun.matrix_world
            gap=min(head.find_nearest(v.co)[3] for v in bar.evaluated_get(dg).data.vertices)
            hits=len(head.overlap(BVHTree.FromObject(bar,dg)))
            print('Glasses',bar['temple'],'gap',round(gap,5),'hits',hits,flush=True)
            if strict:assert not hits and gap<.024,(bar.name,hits,gap)
    if i in (4,16):
        import bags
        bags.check(i,strict)
