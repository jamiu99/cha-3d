"""tools/bl [models/cha.blend] src/range.py -- proof [overhead sit ...]"""
import sys,bpy,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import build,studio,cha,poses,edition

def fit(a,p):
    studio.camera(a,5,0,0,p)
    bpy.context.view_layer.update(); cam=bpy.context.scene.camera; inv=cam.matrix_world.inverted()
    cloud=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render: continue
        pts=np.empty(len(ob.data.vertices)*3,dtype='f'); ob.data.vertices.foreach_get('co',pts)
        m=np.array(inv@ob.matrix_world); cloud.append(pts.reshape(-1,3)@m[:2,:3].T+m[:2,3])
    cloud=np.concatenate(cloud); lo=cloud.min(0); hi=cloud.max(0)
    cam.data.ortho_scale=float((hi-lo).max())*1.126+.115
    from mathutils import Vector
    cam.location+=cam.rotation_euler.to_matrix()@Vector((*((lo+hi)*.5),0))

def main():
    prefix,*subset=edition.args
    final=prefix=='range'; out=edition.SHOW/'poses' if final else edition.TMP;out.mkdir(exist_ok=True,parents=True)
    if not bpy.data.objects.get('CHA'): build.build()
    else: studio.device()
    edition.select()
    bpy.context.scene.cycles.adaptive_threshold=.013 if final else .025
    for i,(name,a,p,face,body) in enumerate(poses.TESTS,1):
        if subset and name not in subset: continue
        cha.set_expression(**face);cha.set_pose(**body);fit(a,p)
        studio.render(out/f'{prefix}-{i:02d}-{name}.png',576 if final else 384,n=48 if final else 16)

if __name__=='__main__': main()
