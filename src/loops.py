"""Render 12.5 fps cycles, with one camera per performance and measured limb lengths."""
import hashlib
import bpy
import numpy as np
from core import D
from edition import CYCLES,PROOF,frames,EDITION
import shoot,studio,beats,arms,grasp,cha,fitting
from mathutils import Vector

# Geometry is not sufficient when the lighting, pile or contact materials change.
# Include the saved rig and render settings; never reuse an earlier edition's PNG.
from pathlib import Path
def recipe():
    h=hashlib.sha256(Path(bpy.data.filepath).read_bytes())
    h.update(EDITION.encode());h.update(bpy.app.version_string.encode())
    for source in sorted(Path(__file__).parent.glob('*.py')):
        h.update(source.name.encode());h.update(source.read_bytes())
    h.update(Path(__file__).with_name('expressions.json').read_bytes())
    return h.digest()

RIG=recipe()


def camera(i):
    shoot.reset()
    if beats.inks is not None:
        mesh=D.objects['Ears • ink folds'].data;mesh.vertices.foreach_set('co',beats.inks);mesh.update()
    if i==13:view=beats.antics.thanks(0)
    else:view=shoot.stage(i)()
    if i==16:view['az']=-84
    view['margin']={2:.795,5:.745,8:.826,20:.793,16:.793,18:.781,6:.826,7:.798,13:.812,12:.766}[i]
    shoot.framing(**view)
    cam=bpy.context.scene.camera
    if i==5:cam.location+=cam.rotation_euler.to_matrix()@Vector((0,.237,0))
    if i==12:cam.location+=cam.rotation_euler.to_matrix()@Vector((0,.093,0))
    if i==6:cam.location+=cam.rotation_euler.to_matrix()@Vector((0,.132,0))
    bpy.context.view_layer.update()


def signature():
    # Check actual geometry and camera rather than just phase numbers. Includes
    # prop positions, visibility and material assignment, not transient data IDs.
    h=hashlib.sha256(RIG+b'512/20/.024')
    scene=bpy.context.scene
    h.update(str(round(scene.camera.data.ortho_scale,5)).encode())
    h.update(bytes([bool(D.objects['CHA']['Vinyl'])]))
    for name in ('Petal','Corneal catch'):
        h.update(str(D.materials[name].node_tree.nodes['Quiet'].inputs[1].default_value).encode())
    for o in scene.objects:
        if o.hide_render or o.type not in ('CAMERA','MESH'):continue
        h.update(np.array(o.matrix_world).round(5).tobytes())
        if o.type=='MESH':
            x=np.empty(3*len(o.data.vertices),dtype='f');o.data.vertices.foreach_get('co',x)
            h.update(x.tobytes());h.update(o.active_material.name.encode())
    return h.hexdigest()


def sample(i,f,rest,strict):
    shoot.reset();beats.act(i,f);bpy.context.view_layer.update()
    assert abs(D.objects['CHA'].matrix_world.determinant()-1)<1.e-5
    values=[]
    for tag in 'lr':
        length,p=arms.measure(tag);delta=length/rest[tag]-1
        # Test all radii in *local* space: body compression has already been
        # measured in world space and should not look like wrist deformation.
        mesh=D.objects['Forearm.'+tag].data
        co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',co)
        rings=co.reshape(-1,arms.SIDES,3);arm=rings[14:arms.RINGS];centre=arm.mean(axis=1,keepdims=True)
        radii=np.linalg.norm(arm-centre,axis=2)
        assert np.all((radii>.218)&(radii<.253)) and np.diff(radii,axis=0).min()>-1.e-5,(i,f,tag,'wrist')
        assert np.linalg.norm(rings[arms.RINGS:]-centre[-1],axis=2).max()<.269,(i,f,tag,'tip')
        assert len(rings)==arms.RINGS+arms.DOME and D.objects.get('Mitten.'+tag) is None
        if strict:assert D.objects['Grip.'+tag]['miss']<.0001,(i,f,tag,'reach')
        assert abs(delta)<.05,(i,f,tag,delta)
        assert (p[-1]-D.objects['Grip.'+tag].matrix_world.translation).length<.0001
        assert (p[0]-D.objects['Shoulder.'+tag].matrix_world.translation).length<.0001
        values.append(f'{tag} {length:.6f} {delta:+.3%} miss {D.objects["Grip."+tag]["miss"]:.4f}')
    print(f'Loop {i:02d}/{f:02d}',*values,flush=True)
    if i!=12 or 6<=f<=10:grasp.verify(i,strict)
    elif i==12:
        if strict:grasp.sweep(i)
        d=grasp.clearance('r','Bun')
        print('Salute approach clearance',f,d,flush=True)
        if strict:assert d>=0,(i,f,d)
    fitting.check(i,strict)
    return signature()


def render(ids,proof):
    scene=bpy.context.scene;scene.render.fps=25;scene.render.fps_base=2
    scene.cycles.adaptive_threshold=.024
    cha.set_pose();bpy.context.view_layer.update()
    rest={tag:arms.measure(tag)[0] for tag in 'lr'}
    for i in ids or CYCLES:
        n=CYCLES[i];folder=frames(i);folder.mkdir(parents=True,exist_ok=True);camera(i)
        for f in PROOF[i] if proof else range(n):
            key=sample(i,f,rest,not proof)
            if f==0:start=key
            dest=folder/f'{f:03d}.png';stamp=dest.with_suffix('.sha256')
            if not proof and dest.exists() and stamp.exists() and stamp.read_text()==key:
                print('Approved 512 proof',i,f,flush=True);continue
            studio.render(dest,512,n=20);stamp.write_text(key)
        if not proof:
            assert sample(i,n,rest,True)==start,(i,'seam mismatch')
            print('Closed cycle',i,n,flush=True)
