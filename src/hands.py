"""Close-up proof: six gestures, character front / right / palm / dorsal."""
from pathlib import Path
import sys,bpy
from mathutils import Vector as V,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import cha,studio,clay,poses,reactions,fruit,arms,grasp
from core import D

NAMES=('rest','wave','shrug','cheeks','point','melon')
VIEWS=('front','side','palm','back')


def gesture(name):
    clay.clear()
    if name=='rest':cha.set_expression();cha.set_pose()
    elif name=='shrug':reactions.shrug()
    elif name=='melon':fruit.snack()
    else:
        _,_,_,expression,pose=next(t for t in poses.TESTS if t[0]==name)
        cha.set_expression(**expression);cha.set_pose(**pose)
    bpy.context.view_layer.update()
    grasp.sweep(0)
    if name=='melon':grasp.verify(2)


def focus(view,name):
    """Keep the real pose; only cut away occluders for the inspection angles."""
    cam=bpy.context.scene.camera;cam.data.type='ORTHO';cam.data.ortho_scale=1.253
    g=D.objects['Grip.r'];p=g.matrix_world.translation.copy();_,arc=arms.measure('r')
    middle=p.lerp(arc[15],.351)
    if view in ('front','side'):
        z=V((0,-1,.046) if view=='front' else (1,0,.065)).normalized();up=V((0,0,1))
    else:
        # Look normally onto the hand in the transported grip frame. Digits up.
        up=(arc[-1]-arc[-2]).normalized()
        finger=g.matrix_world.to_3x3().col[2]
        z=finger.rotation_difference(up)@g.matrix_world.to_3x3().col[1]
        if view=='back':z=-z
        # Looking slightly down the fingers also keeps the shoulder-side
        # opening of the cutaway sleeve out of the inspection view.
        tilt=.22+max(0,z.dot((arc[0]-p).normalized()))*.64
        z=(z+tilt*up).normalized()
        middle=p.lerp(arc[15],.272)
        cam.data.ortho_scale=1.036
        if name=='cheeks' and view=='palm':
            middle=p+.151*up;cam.data.ortho_scale=.65
    x=up.cross(z).normalized();y=z.cross(x).normalized()
    cam.rotation_euler=Matrix((x,y,z)).transposed().to_euler();cam.location=middle+z*8
    bpy.context.view_layer.update()


def render():
    prefix,*choices=sys.argv[sys.argv.index('--')+1:];final=prefix=='hands'
    studio.device();clay.materials();scene=bpy.context.scene
    scene.cycles.adaptive_threshold=.016 if final else .027
    out=ROOT/'renders'/'tmp'/prefix;out.mkdir(parents=True,exist_ok=True)
    # Keep full-character frames adjacent; switching the visible groom set
    # per tile would force Cycles to reload the portrait kernels six times.
    for i,group in [(i,group) for group in (VIEWS[:1],VIEWS[1:]) for i in range(len(NAMES))]:
        name=NAMES[i]
        views=[v for v in group if not choices or v in choices or name in choices or f'{name}:{v}' in choices]
        if not views:continue
        gesture(name)
        for j,view in enumerate(VIEWS):
            if view not in views:continue
            # Technical cuts keep the original hand, sleeve, pile and lighting.
            # The watermelon is retained in front and side views only.
            hidden=[]
            for obj in scene.objects:
                if obj.type not in ('MESH','CURVES') or obj.hide_render:continue
                if obj.name in ('Forearm.r','Pile / Forearm.r','Sleeve.r','Coverstitch.r'):continue
                if view=='front':continue
                if view=='side' and name=='melon' and obj.name in D.collections[clay.COL].objects:continue
                obj.hide_render=True;hidden.append(obj)
            focus(view,name)
            studio.render(out/f'{i+1}-{j+1}-{name}-{view}.png',512 if final else 432,n=32 if final else 16)
            for obj in hidden:obj.hide_render=False

if __name__=='__main__':render()
