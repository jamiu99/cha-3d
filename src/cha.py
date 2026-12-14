"""Public posing API, inside Blender. Parameters are screen-relative in front view."""
from pathlib import Path
import json
from math import radians,sin,cos
import bpy
from mathutils import Vector, Euler, Matrix
from core import D, smooth
import body,arms,look
from face import face

PRESETS=json.loads(Path(__file__).with_name('expressions.json').read_text(encoding='utf8'))
PORTRAITS=PRESETS.pop('_portraits')


def perform(preset,*,face=None,frame=None,**pose):
    """Expression plus its head direction, with optional overrides for both."""
    pose.setdefault('head',PORTRAITS[preset][1:])
    set_expression(preset,frame=frame,**(face or {}))
    return set_pose(frame=frame,**pose)

def set_expression(preset='default',*,frame=None,**controls):
    p={**PRESETS['default'],**PRESETS[preset],**controls}
    for k,v in p.items():
        if k not in PRESETS['default'] or not 0<=v<=1: raise ValueError(f'{k}={v}')
    face(p,frame);look.expression(p,frame)
    D.objects['Head']['expression']=json.dumps(p)
    return p


def motion(name,rotation,frame,offset=(0,0,0)):
    o=D.objects[name]; o.location=Vector(o['bind'])+Vector(offset)
    o.rotation_euler=Euler(tuple(map(radians,rotation)),'ZXY')
    if frame is not None:
        for path in ['rotation_euler','location']: o.keyframe_insert(data_path=path,frame=frame)


def set_pose(*,head=(0,0,0),arm_l=(0,0,0),arm_r=(0,0,0),hand_l=(0,0),hand_r=(0,0),
             leg_l=(0,0),leg_r=(0,0),tail=(0,0,0),point_l=0,point_r=0,
             root=(0,0,0),position=(0,0,0),ik_l=None,ik_r=None,frame=None):
    """Degrees. Head: nod, tilt, turn. Arms: spread, reach, curl. Hands: roll, flex. Feet: kick, splay."""
    motion('CHA',root,frame,position)
    motion('Head',head,frame,(-.023,0,-.123+min(.154,.0041*(abs(head[0])+abs(head[1])))))
    misses={}
    for side,tag in body.SIDES:
        arm,hand=(arm_l,hand_l) if side<0 else (arm_r,hand_r)
        ik=ik_l if side<0 else ik_r
        if ik is not None:
            opts={'point':point_l if side<0 else point_r}
            opts.update(ik if isinstance(ik,dict) else {'target':ik})
            _,misses[tag]=arms.solve(side,tag,**opts,frame=frame)
        else: _,misses[tag]=arms.fk(side,tag,head,arm,hand,point_l if side<0 else point_r,frame)
    body.trousers({'l':leg_l,'r':leg_r},frame)
    motion('Tail',tail,frame)
    return misses


def put_hand(tag,target,*,fingers=None,normal=None,elbow=None,roll=None,point=0,frame=None):
    """Place palm in world space; return (Grip object, residual distance)."""
    side={'l':-1,'r':1}[tag]
    bpy.context.view_layer.update()
    inv=D.objects['CHA'].matrix_world.inverted()
    def pos(x): return None if x is None else inv@Vector(x)
    def vec(x): return None if x is None else inv.to_3x3()@Vector(x)
    current=D.objects['Grip.'+tag]
    tuck=current['tuck'] if roll is None else 0
    if roll is None:roll=current['shoulder_roll']
    grip,_=arms.solve(side,tag,pos(target),fingers=vec(fingers),normal=vec(normal),elbow=pos(elbow),
                      roll=roll,point=point,frame=frame,tuck=tuck)
    bpy.context.view_layer.update()
    return grip,(grip.matrix_world.translation-Vector(target)).length


def attach_prop(tag,obj,offset=(0,.19,0),rotation=(0,0,0)):
    obj.parent=D.objects['Grip.'+tag]; obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.location=offset; obj.rotation_mode='XYZ'; obj.rotation_euler=tuple(map(radians,rotation))
