"""Read back hand contact at the actual prop surface, excluding the plush fibre layer.

The paw's hard surface is slightly inside the pile. Positive distances below
about .02 are the compression allowance, not a desired gap between rendered parts.
"""
import bpy,arms
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np
from core import D
from clay import COL

# Index, participating hands and the prop's contact material. For symmetric
# hand-to-hand contact it suffices to query from one side.
CONTACTS={1:('lr','Leaf'), 2:('lr','Leaf'), 3:('l','Leaf'), 6:('lr','Bun'),
          8:('lr','Seafoam'),11:('l','Leather'),12:('r','Bun'),13:('l','Forearm.r'),
          14:('l','Forearm.r'),17:('lr','Titanium'),18:('lr','Pulse'),19:('lr','Jet')}


def exposed(palm):
    # Start no later than the cuff. At rest the shoulder seats deep inside
    # the torso; check the exposed paw and one extra ring under that cuff.
    cuff=palm.get('cuff_arc',.527)
    base=max(0,int(cuff*(arms.RINGS-1)/arms.LENGTH)-1)*arms.SIDES
    points=[v.co.copy() for v in palm.data.vertices[base:]]
    faces=[tuple(j-base for j in f.vertices) for f in palm.data.polygons if min(f.vertices)>=base]
    return points,faces


def sweep(i):
    """Both paws vs. visible mesh surfaces, including the non-gripping side."""
    graph=bpy.context.evaluated_depsgraph_get();hands={}
    for tag in 'lr':
        palm=D.objects['Forearm.'+tag];points,faces=exposed(palm)
        world=[palm.matrix_world@v for v in points]
        hands[tag]=(np.min(world,axis=0),np.max(world,axis=0),world,faces)
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render or ob.name.startswith(('Sleeve.','Coverstitch')):continue
        ev=ob.evaluated_get(graph);corners=[ev.matrix_world@Vector(c) for c in ev.bound_box]
        lo=np.min(corners,axis=0);hi=np.max(corners,axis=0);tree=None
        for tag,(a,b,world,faces) in hands.items():
            # Power's plush deltoid is part of that arm, not a prop.
            if ob.name=='Forearm.'+tag or ob.get('deltoid')==tag:continue
            if (a>hi).any() or (b<lo).any():continue
            if tree is None:tree=BVHTree.FromObject(ob,graph)
            inv=ev.matrix_world.inverted()
            pairs=BVHTree.FromPolygons([inv@v for v in world],faces).overlap(tree)
            assert not pairs,(i,tag,ob.name,'overlap',len(pairs))
    print(f'Paw sweep {i:02d} clear',flush=True)


def clearance(side,kind):
    palm=D.objects['Forearm.'+side]
    start=(arms.RINGS-8)*arms.SIDES
    points,faces=exposed(palm)
    if kind in ('Bun','Forearm.r'):
        objects=[next(o for o in D.objects if o.name.startswith(kind))]
    else:
        objects=[o for o in D.collections[COL].objects if o.type=='MESH' and o.active_material.name==kind]
    minimum=1.
    graph=bpy.context.evaluated_depsgraph_get()
    for ob in objects:
        local=ob.matrix_world.inverted()@palm.matrix_world
        to_world=ob.matrix_world.to_3x3()
        tree=BVHTree.FromObject(ob,graph)
        surface=BVHTree.FromPolygons([local@v for v in points],faces)
        intersections=surface.overlap(tree)
        if intersections:
            print('Intersect',side,ob.name,'pairs',len(intersections),flush=True)
            return -1.
        for v in palm.data.vertices[start:]:
            p=local@v.co
            point,n,_,dist=tree.find_nearest(p,.062)
            if point is not None:
                d=p-point
                minimum=min(minimum,(to_world@d).length*(1 if d.dot(n)>=0 else -1))
    return minimum


def verify(i,strict=True):
    bpy.context.view_layer.update()
    if strict and i!=15:sweep(i)  # 15 checks before the bisect operation
    if i not in CONTACTS:return
    tags,mat=CONTACTS[i]
    for tag in tags:
        d=clearance(tag,mat)
        print(f'Contact {i:02d} {tag} {mat} surface {d:+.5f}',flush=True)
        if strict:assert 0<=d<=.024,(i,tag,mat,d)
