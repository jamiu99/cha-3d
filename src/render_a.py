"""Render from the SAVED file. Use -- proof for small camera tests."""
from pathlib import Path
import sys,bpy
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import studio,edition,math

VIEWS=[('front',0,-.30),('three',43,0),('side',90,.26),('rear',180,.30),('back',142,.655)]

def plates(proof,include_closeup=True,only_closeup=False):
    studio.device(); edition.select(); s=bpy.context.scene
    s.cycles.adaptive_threshold=.025 if proof else .012
    target=edition.TMP if proof else edition.SHOW/'plates'
    target.mkdir(exist_ok=True,parents=True)
    width=480 if proof else 1280; height=width*15//16
    for name,angle,shift in (() if only_closeup else VIEWS):
        s.objects['CHA'].rotation_euler.z=-math.radians(angle)
        studio.camera(0,4.51,1.82,shift,0)
        studio.render(target/f'view-{name}.png',width,height,16 if proof else 80)
    if not include_closeup:return
    s.objects['CHA'].rotation_euler.z=0
    studio.camera(0,1.405,2.465,-.023,0)
    studio.render((target if proof else target.parent)/'face-closeup.png',512 if proof else 1536,n=24 if proof else 96)

if __name__=='__main__': plates('proof' in sys.argv,'plates' not in sys.argv,'closeup' in sys.argv)
