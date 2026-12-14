"""tools/bl models/cha.blend src/render_b.py -- vinyl expressions [laugh ...]"""
from pathlib import Path
from math import sin,radians
import sys,bpy
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import cha,studio,build,poses,grasp,edition


def main():
    prefix,*subset=edition.args
    final=prefix=='expressions'; out=edition.SHOW/'faces' if final else edition.TMP; out.mkdir(exist_ok=True,parents=True)
    assert not set(subset)-cha.PORTRAITS.keys(), subset
    if not bpy.data.objects.get('CHA'): build.build()
    else: studio.device()
    edition.select()
    bpy.context.scene.cycles.adaptive_threshold=.013 if final else .026
    for i,(name,(label,nod,tilt,turn)) in enumerate(cha.PORTRAITS.items(),1):
        if subset and name not in subset: continue
        # Bring the hands forward just inside the portrait crop.
        misses=cha.perform(name,tail=(0,-19,0),**poses.pair(1.009,-1.115,1.074,
                          (0,0,1),(-1,0,0),(1.36,-.725,1.297),.86))
        bpy.context.view_layer.update();assert max(misses.values())<1e-4
        grasp.sweep(i)
        # Frame the actor in the original jersey. No detached bust or substitute collar.
        studio.camera(0,3.07+.14*cha.PRESETS[name].get('puff',0)**4,
                      2.523+.003*abs(tilt),-.023+.18*sin(radians(tilt)),1)
        studio.render(out/f'{prefix}-{i:02d}-{name}.png',576 if final else 448,n=64 if final else 18)

if __name__=='__main__': main()
