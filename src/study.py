"""Look-development contact frames at <=512 pixels. One process, serial renders."""
import sys,bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import build,cha,studio
prefix,*shots=sys.argv[sys.argv.index('--')+1:]
cha.PRESETS.update(wet=dict(tear=.92,blush=.72,brow_l=.65,brow_r=.78,brow_tilt_l=.15,brow_tilt_r=.19),
                   max=dict(smile=1,jaw_open=1,tongue=1,blink_l=1,eye_smile=1,look_x=.2),
                   stress=dict(smirk=.7,smile=.3,jaw_open=.36,tongue=.7,mouth_o=.3,blink_r=.84,blink_l=.15,look_x=1,look_y=0,brow_l=1,brow_r=1,brow_arch=.9,puff=.9),
                   test=dict(frown=.9,jaw_open=0,blink_l=.3,blink_r=.45,look_x=0,look_y=.9,brow_r=1,brow_l=1,brow_tilt_l=1,brow_tilt_r=1,puff=.85))
if not bpy.data.objects.get('CHA'): build.build()
else: studio.device()
views={'head':(0,3.06,2.825,0,0),'turn':(35,3.06,2.825,0,0),'side':(90,2.64,2.825,-.04,0),
       'detail':(0,1.55,2.557,0,0),'lip':(20,.83,2.38,-.38,-5),'lid':(40,1.51,2.595,-.7,0)}
views.update(front=(0,4.28,1.91,0),quarter=(35,4.28,1.91,0),profile=(90,4.28,1.91,.33),
             rear=(180,4.28,1.91,.45),back=(142,4.45,1.91,.615),
             tuft=(0,1.68,.63,-1.653),macro=(0,.71,2.691,.321,0),
             foot=(31,1.13,.39,-.69),
             knit=(22,2.3,1.14,0),paw=(51,1.48,1.165,.757),feet=(0,2.56,.641,0),
             whole=(0,4.28,1.91,-.349),bout=(0,4.28,1.91,-.349))
for shot in shots:
    name,_,preset=shot.partition(':'); cha.set_expression(preset or 'default')
    if name=='bout': cha.set_pose(head=(6,-9,10),arm_l=(68,18,21),arm_r=(15,58,45),hand_l=(35,-7),leg_r=(36,8),tail=(0,14,-5))
    studio.camera(*views[name]); studio.render(ROOT/'renders'/'tmp'/f'{prefix}-{shot.replace(":","-")}.png',512)
