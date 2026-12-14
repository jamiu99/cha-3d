"""tools/bl src/build.py -- $PWD/models/cha.blend"""
from pathlib import Path
import sys,bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import core, studio, palette, cha, features, nap, body, wardrobe, brush, comics, arms

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.setup(); palette.setup(); comics.materials()
    core.pivot('CHA',(0,0,0),None); core.pivot('Head',(0,0,2.35))
    core.pivot('Tail',body.TAIL_ROOT)
    for side,tag in body.SIDES:
        core.pivot('Shoulder.'+tag,tuple(body.shoulder(side)))
        core.D.objects['CHA']['arm_length']=arms.LENGTH
        core.pivot('Grip.'+tag,(0,0,0)).empty_display_type='ARROWS'
    cha.set_expression(); features.nose(); features.ears()
    wardrobe.setup(); cha.set_pose(); brush.create()
    nap.setup(); palette.cheeks(); nap.paw_light(); nap.fibre_tone()
    import look
    look.setup()
    studio.camera(0,4.49,1.82,-.305,0)
    guide=bpy.data.texts.new('00 · CHA | START HERE')
    guide.write('''CHA   /   Portrait rig     •     Fixed length, seamless round paws
Front is −Y. Screen left = l. Visible geometry, procedural pile, lights and camera are local.
Select CHA > Object > Custom Properties > Vinyl. Off = A (short pile), On = B (vinyl, default).
B: jaw opening fades white to pink. Raise gleam to 1 for wet eyes.
Groom preview disabled for speed. Render in Cycles (F12) to see both finishes.

With the project folders in their original layout, Blender Python console:
import bpy, sys
sys.path.insert(0, bpy.path.abspath('//../src'))
from look import set_look
set_look('B')                 # or 'A'; no file reload
from cha import perform, set_expression, set_pose, put_hand, attach_prop
perform('stars')              # preset with matching head direction
set_expression('laugh', blink_l=.32, jaw_open=.68)
set_pose(head=(4, -7, 12), arm_l=(26, 20, 8))
palm, miss = put_hand('r', (.71,-1.48,1.57), roll=1, fingers=(0,-1,.04), normal=(0,0,1))
set_expression(); set_pose()  # reset static pose

For baked motion start with a clean file and call each API with frame=1, 2, ...
See docs/controls.md. Nothing runs automatically on load.
''')
    root=core.D.objects['CHA'];bpy.context.view_layer.objects.active=root;root.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active; space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'; space.region_3d.view_perspective='CAMERA'
    bpy.context.view_layer.update()

def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene.render.filepath='//../renders/'
    # Factory workspaces can retain a local file browser directory even
    # in a scene without external assets. Reset inactive file browsers too.
    for scr in bpy.data.screens:
        for area in scr.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    # The DNA buffer is fixed-size. Clear any bytes after
                    # the new terminator as well as the visible string.
                    space.params.directory=b' '*max(64,len(space.params.directory))
                    space.params.directory=b'//'
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)

if __name__=='__main__':
    build(); save(sys.argv[sys.argv.index('--')+1])
