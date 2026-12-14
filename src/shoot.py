"""Serial Cycles batch. Load cha.blend first; tools/sticker wraps this script."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import clay,studio,cha,importlib
from edition import OUT,TMP,TITLES,stem,args,select
from mathutils import Vector
from math import radians


def framing(az=0,pitch=2,margin=.85,roll=0,dist=None,bottom=None):
    studio.camera(az,5,1.98,0,pitch);cam=bpy.context.scene.camera
    cam.rotation_euler.rotate_axis('Z',radians(roll))
    if dist:cam.location=Vector((0,0,1.98))+cam.rotation_euler.to_matrix()@Vector((0,0,dist))
    bpy.context.view_layer.update(); inv=cam.matrix_world.inverted(); cloud=[]
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render or ob.get('unframed'):continue
        verts=np.empty(3*len(ob.data.vertices),dtype='f');ob.data.vertices.foreach_get('co',verts)
        m=np.array(inv@ob.matrix_world);coords=verts.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        pts=coords[:,:2]
        if dist:pts=pts*dist/-coords[:,2:3]
        cloud.append(pts)
    pts=np.concatenate(cloud);lo,hi=pts.min(0),pts.max(0)
    if bottom is not None:lo[1]=bottom-1.98
    mid=(lo+hi)/2;size=float((hi-lo).max()/margin+.069)
    if bottom is not None:mid[1]=hi[1]-.433*size
    cam.data.shift_x=cam.data.shift_y=0
    if dist:
        cam.data.type='PERSP';cam.data.lens=cam.data.sensor_width*dist/size
        cam.data.shift_x=float(mid[0]/size);cam.data.shift_y=float(mid[1]/size)
    else:
        cam.data.ortho_scale=size
        cam.location+=cam.rotation_euler.to_matrix()@Vector((*mid,0))
    bpy.context.view_layer.update()
    return size


def stage(index):
    return importlib.import_module(('fruit','reactions','antics','workday')[(index-1)//5]).SCENES[(index-1)%5]


def reset():
    clay.clear()
    s=bpy.context.scene;s.cycles.transparent_max_bounces=14
    for o in s.objects:
        if o.type=='LIGHT':o.hide_render=False


def main():
    prefix,*numbers=args
    import grasp,fitting
    select();studio.device();clay.materials()
    indices=list(map(int,numbers)) or range(1,len(TITLES)+1)
    if prefix in ('anim','motion'):
        import loops;loops.render(list(map(int,numbers)),prefix=='motion');return
    final=prefix=='static';out=OUT/'static' if final else TMP;out.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene; scene.cycles.adaptive_threshold=.011 if final else .022
    for i in indices:
        reset(); view=stage(i)(); size=framing(**view)
        if final:
            for t in 'lr':assert scene.objects['Grip.'+t]['miss']<.0001,(i,t,'reach')
            grasp.verify(i);fitting.check(i)
        print('Scene',i,'frame width',round(size,4),flush=True)
        name=stem(i) if final else f'{prefix}-{i:02d}'
        studio.render(out/(name+'.png'),1024 if final else 448,n=64 if final else 18)

if __name__=='__main__':main()
