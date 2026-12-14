import bpy, math
from mathutils import Vector
from core import D,link

def device():
    p=bpy.context.preferences.addons['cycles'].preferences
    scene=bpy.context.scene
    # Cycles only registers the backends compiled for this platform.
    for backend in ('OPTIX','METAL','CUDA','HIP','ONEAPI'):
        try:
            p.compute_device_type=backend
            p.refresh_devices()
        except (TypeError,ValueError,RuntimeError):
            continue
        if not any(d.type==backend for d in p.devices):continue
        for d in p.devices:d.use=(d.type==backend)
        scene.cycles.device='GPU'
        return
    scene.cycles.device='CPU'

def setup():
    s=bpy.context.scene; s.render.engine='CYCLES'; device()
    s.render.film_transparent=True; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    s.render.resolution_percentage=100; s.render.fps=24
    s.render.resolution_x=s.render.resolution_y=1200
    c=s.cycles; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=3
    c.samples=64; c.use_denoising=True; c.adaptive_threshold=.022
    c.pixel_filter_type='BLACKMAN_HARRIS'; c.filter_width=1.25
    s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.exposure=-.27
    s.world=D.worlds.new('Pearl cove'); s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.552,.549,.546,1)
    def panel(name,pos,power,width,height,tint,spec=1):
        data=D.lights.new(name,'AREA'); data.energy=power; data.color=tint
        data.shape='RECTANGLE'; data.size=width; data.size_y=height
        o=link(name,data,'90   /   Softboxes'); o.location=pos
        o.rotation_euler=(Vector((0,0,2.15))-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_glossy=bool(spec)
    panel('Silk · key',(-4.55,-5.9,7.75),1020,6.3,5.7,(1,.995,.99))
    panel('Book · fill',(4.75,-4.7,4.5),171,6,5,(.975,.989,1),False)
    panel('Halo · edge',(1.5,4.2,7.8),535,6.9,5.8,(1,.99,.986))
    panel('Bounce · low',(-1,-5,-.7),104,6,4,(1,.98,.96),False)
    panel('Strip · back',(-4,4,3.7),196,5,5,(1,.99,.98),False)
    s.camera=link('CHA • portrait',D.cameras.new('Orthographic'),'90   /   Softboxes')
    camera()

def camera(angle=0,scale=4.48,z=1.91,x=-.22,pitch=2.2,y=0):
    o=bpy.context.scene.camera; o.data.type='ORTHO'; o.data.ortho_scale=scale
    a=math.radians(angle); p=math.radians(pitch)
    v=Vector((math.sin(a)*math.cos(p),-math.cos(a)*math.cos(p),math.sin(p)))
    o.location=v*10+Vector((x*math.cos(a),x*math.sin(a)+y,z)); o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()

def render(path,w=480,h=None,n=16):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h or w
    s.render.use_persistent_data=True
    # File stamps include the absolute source path even without a visible overlay.
    s.render.use_stamp_filename=False
    s.cycles.samples=n; s.render.filepath=str(path); bpy.ops.render.render(write_still=True)
