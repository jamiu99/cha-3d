"""Small deterministic mesh vocabulary. Coordinates in model space, +Z up, -Y front."""
import math
from math import pi, sin, cos, sqrt
import bpy, bmesh
from mathutils import Vector, Matrix

TAU = 2*pi
D = bpy.data

def clamp(x, a=0., b=1.):
    return max(a,min(b,x))

def mix(a,b,t):
    return (1-t)*a+t*b

def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)

def polar(n):
    return (i*TAU/n for i in range(n))

def signed(x,p):
    return math.copysign(abs(x)**p,x)

def link(name, data, group, parent=None):
    o=D.objects.new(name,data)
    coll=D.collections.get(group)
    if not coll:
        coll=D.collections.new(group)
        bpy.context.scene.collection.children.link(coll)
    coll.objects.link(o)
    if parent:
        p=D.objects[parent]
        o.parent=p
        o.matrix_parent_inverse=Matrix.Translation(-Vector(p['bind']))
    return o

def pivot(name, center, parent='CHA'):
    o=link(name,None,'00   /   Performance',parent)
    o.location=center
    o['bind']=center
    o.empty_display_type='CIRCLE'
    o.empty_display_size=.16
    o.rotation_mode='ZXY'
    return o

class Surface:
    def __init__(self, *mats):
        self.verts=[]; self.faces=[]; self.materials=mats; self.ids=[]; self.nap=[]
        self.uv=[]; self.shade={}

    def point(self,xyz,nap=1.):
        self.nap.append(nap)
        self.verts.append(tuple(xyz))
        return len(self.verts)-1

    def ring(self, xyzs, nap=1.):
        return [self.point(p,nap) for p in xyzs]

    def face(self,inds,mat=0,uv=None):
        self.faces.append(tuple(inds)); self.ids.append(mat)
        if uv: self.uv.extend(uv)

    def bridge(self, a,b,mat=0, closed=True,uv=None):
        assert len(a)==len(b)
        n=len(a)
        for i in range(n if closed else n-1):
            j=(i+1)%n
            self.face((a[i],a[j],b[j],b[i]),mat,uv(i) if uv else None)

    def finish(self,name,group='10   /   Portrait',parent='Head',sub=1,frame=None):
        """Pose edits use exactly the same topology as the bind. No drivers or callbacks."""
        obj=D.objects.get(name)
        if obj:
            assert len(obj.data.vertices)==len(self.verts),name
            if frame is not None:
                bake(obj,self.verts,frame)
            else:
                obj.data.vertices.foreach_set('co',[x for v in self.verts for x in v]); obj.data.update()
            return obj
        me=D.meshes.new(name)
        obj=link(name,me,group,parent)
        me.from_pydata(self.verts,[],self.faces)
        for m in self.materials: me.materials.append(D.materials[m])
        me.polygons.foreach_set('material_index',self.ids)
        if self.uv:
            uvs=me.uv_layers.new(name='Yarn')
            uvs.data.foreach_set('uv',[x for v in self.uv for x in v])
        nap=me.attributes.new('nap','FLOAT','POINT'); nap.data.foreach_set('value',self.nap)
        if self.shade:
            shade=me.attributes.new('cleft','FLOAT','POINT')
            shade.data.foreach_set('value',[self.shade.get(i,0.) for i in range(len(self.verts))])
        bm=bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.update()
        if sub:
            mod=obj.modifiers.new('Limit surface','SUBSURF'); mod.levels=mod.render_levels=sub
        return obj

def bake(obj,verts,f):
    # Relative one-hot samples: each key peaks at its sample frame. Also works
    # with a nonuniform timeline. Author in increasing frame order.
    if not obj.data.shape_keys: obj.shape_key_add(name='Bind')
    keys=obj.data.shape_keys.key_blocks
    prev=keys[-1]
    key=obj.shape_key_add(name=f'Sample {f:04d}',from_mix=False)
    key.data.foreach_set('co',[x for p in verts for x in p])
    if len(keys)>2:
        t=int(prev.name.split()[-1]); assert t<f, 'Bake in increasing order'
        prev.value=0; prev.keyframe_insert('value',frame=f)
        key.value=0; key.keyframe_insert('value',frame=t)
    key.value=1; key.keyframe_insert('value',frame=f)

def oval(s,fn,n=40,rings=24,mat=0):
    last=None
    for i in range(1,rings):
        a=pi*(i/rings-.5)
        row=s.ring(fn(sin(t)*cos(a),-cos(t)*cos(a),sin(a)) for t in polar(n))
        if last: s.bridge(last,row,mat)
        else: s.face(row,mat)
        last=row
    s.face(last,mat)

def stroke(s,path,width,mat=0,n=10,axis=(0,1,0),loop=False,depth=1.):
    """Sweep with rounded caps. Width is radius, scalar or per knot."""
    pts=list(map(Vector,path)); L=len(pts); first=last=None
    for i,p in enumerate(pts):
        d=(pts[(i+1)%L if loop else min(L-1,i+1)]-pts[i-1 if i or loop else 0]).normalized()
        x=d.cross(Vector(axis)).normalized(); y=d.cross(x)
        r=width[i] if isinstance(width,list) else width
        caps=[0] if loop or i not in (0,L-1) else ([-1.4,-.85,0] if i==0 else [0,.85,1.4])
        for a in caps:
            ring=s.ring(p+r*(sin(a)*d+cos(a)*(x*cos(t)+y*sin(t)*depth)) for t in polar(n))
            if last: s.bridge(last,ring,mat)
            elif not loop: s.face(ring,mat)
            if first is None: first=ring
            last=ring
    if loop: s.bridge(last,first,mat)
    else: s.face(last,mat)

def rectangle(grid,x0,x1,z0,z1):
    # clockwise in the x,z plane, starting at twelve o'clock
    m=(x0+x1)//2
    return ([grid[x,z1] for x in range(m,x1)] + [grid[x1,z] for z in range(z1,z0,-1)] +
            [grid[x,z0] for x in range(x1,x0,-1)] +
            [grid[x0,z] for z in range(z0,z1)] + [grid[x,z1] for x in range(x0,m)])
