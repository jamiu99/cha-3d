"""Shot-space tummy acting. The saved neutral rig is never edited.

The movement is two shears, not a scale: advect a horizontal slice, then
lift the front of that slice according to its new horizontal coordinates.
Each triangular Jacobian has unit determinant. Apply exactly the same field
to the hip and the knit (including both lines of stitching).
"""
import numpy as np
from core import D

HIP='Hip • seamless feet'
TEE='Mint • crewneck'
SEAM='Coverstitch • hem & neck'
_original={}


def coords(mesh):
    a=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',a)
    return a.reshape(-1,3)


def put(mesh,xyz):
    mesh.vertices.foreach_set('co',np.ascontiguousarray(xyz,dtype=np.float32).ravel());mesh.update()


def reset():
    # Hip vertices are rebuilt from the leg pose. The two jersey meshes are
    # normally static; restore their original bytes even between random seeks.
    for name,a in _original.items():put(D.objects[name].data,a)
    _original.clear()


def smooth(t):
    k=np.clip(t,0.,1.)
    return k*k*(3.-2.*k)


def field(points,forward,lift,side=0):
    x,y,z=points.T
    weight=smooth((z-.12)/.64)*smooth((1.675-z)/.83)
    x+=side*weight;y-=forward*weight
    z+=lift*smooth((-y-.565)/.55)*np.exp(-(x/.91)**4)


def jacobian(forward,lift,side):
    # Numerical local volume on a regular lattice, including the transition
    # at both ends of the hem. Independent of tessellation and open cuffs.
    points=np.mgrid[-1.28:1.28:11j,-1.3:.2:13j,0:1.81:15j].reshape(3,-1).T
    columns=[]
    for delta in np.eye(3)*1.e-5:
        a=points+delta;b=points-delta
        field(a,forward,lift,side);field(b,forward,lift,side)
        columns.append((a-b)/2.e-5)
    return np.linalg.det(np.stack(columns,axis=-1))


def act(forward,lift=0,side=0):
    assert np.max(abs(jacobian(forward,lift,side)-1))<1.e-6
    straps=[o.name for o in D.objects if o.get('strap')]
    for name in (TEE,SEAM,HIP,*straps):
        mesh=D.objects[name].data;xyz=coords(mesh)
        if name in (TEE,SEAM) and name not in _original:_original[name]=xyz.copy()
        field(xyz,forward,lift,side);put(mesh,xyz)


# Positive = lead with the front of the shirt. The lowest hem follows the
# recoil later than the head, with a smaller reverse swing a further beat on.
# Values are offsets, in character units, never multipliers of limb length.
GAIN={2:(.014,.036,.022),5:(.104,.111,.038),8:(.026,.026,0),
      20:(.021,.057,.009),16:(.079,.096,.024),18:(.004,.022,.008),
      6:(.026,.034,.054),7:(.046,.058,.042),13:(.045,.103,.019),12:(.056,.082,.014)}


def volume(mesh):
    # Independent check on the actual closed, triangulated hip cage. A tiny
    # finite-element residual remains because the field is nonlinear across
    # each planar triangle. Compare at the SAME leg pose before/after follow.
    xyz=coords(mesh).astype('d')
    indices=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',indices)
    a,b,c=xyz[indices.reshape(-1,3).T]
    return np.einsum('ij,ij->',a,np.cross(b,c))/6


def follow(i,late,older):
    f,h,s=GAIN[i]
    # Keep the straighter bell hem quiet relative to the bouncy face.
    f,h,s=.66*f,.68*h,.72*s
    push=-f*(.72*late+.28*older);lift=h*(.79*late+.21*older);side=s*older
    mesh=D.objects[HIP].data;before=volume(mesh)
    act(push,lift,side)
    error=abs(volume(mesh)/before-1)
    assert error<.003,(i,'hip cage volume',error)
    print(f'Abdomen {i:02} delayed {late:+.5f} {older:+.5f} xyz {side:+.5f} {-push:+.5f} {lift:+.5f} volume error {error:.7%}',flush=True)
