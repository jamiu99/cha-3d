"""Blender 5: tools/bl models/cha.blend web/export.py -- "$PWD/web/assets/cha.bin"
No render, save, or external textures. Read the source next to the selected rig.
"""
import json, struct, sys, zlib
from pathlib import Path
import bpy
import numpy as np

sys.dont_write_bytecode = True
blend = Path(bpy.data.filepath)
root = blend.parent if (blend.parent / 'src').is_dir() else blend.parent.parent
sys.path.insert(0, str(root / 'src'))
import cha, body, arms, look

out = Path(sys.argv[sys.argv.index('--') + 1])
if not out.is_absolute():
    out = Path(__file__).resolve().parents[1] / out
buf = bytearray()
parts, faces, feet = {}, {}, {}
objects, weights, bind = {}, {}, {}
D = bpy.data.objects


def save(a, dtype):
    offset = len(buf)
    a = np.ascontiguousarray(a, dtype=dtype)
    buf.extend(a.tobytes())
    if len(buf) & 1:
        buf.append(0)
    return [offset, a.size]


def column(data, name, width=1, dtype=np.float32):
    a = np.empty(len(data) * width, dtype=dtype)
    data.foreach_get(name, a)
    return a if width == 1 else a.reshape(-1, width)


def stencil(me):
    # Catmull-Clark limit at existing quad vertices. Preserve borders and caps.
    polygons = me.polygons
    count = column(polygons, 'loop_total', dtype=np.int32)
    start = column(polygons, 'loop_start', dtype=np.int32)[count == 4]
    corners = column(me.loops, 'vertex_index', dtype=np.int32)[start[:, None] + np.arange(4)]
    a = corners.ravel()
    n = np.bincount(a, minlength=len(me.vertices))
    k = np.where(n == 4, 1 / 36., 0.)[:, None].astype('f')
    def smooth(p):
        neighbours = np.roll(corners, 1, 1).ravel()
        diag = np.roll(corners, 2, 1).ravel()
        add = np.zeros_like(p)
        np.add.at(add, a, p[neighbours] * 4 + p[diag])
        return p + k * (add - 20 * p)
    return smooth


def points(name):
    p = column(objects[name].data.vertices, 'co', 3)
    return weights[name](p) if name in weights else p


def arm_sections(p):
    # Recover the actual cross-sections from the evaluated single skin. The
    # entire dome belongs to the last arc frame, including its axial relief.
    n, k = arms.RINGS, arms.SIDES
    assert len(p) == (n + arms.DOME) * k and k % 4 == 0
    rows = p.astype('f8').reshape(-1, k, 3)
    centers = rows[:n].mean(axis=1)
    ex, ey = rows[:n, 0] - centers, rows[:n, k//4] - centers
    ex /= np.linalg.norm(ex, axis=1, keepdims=True)
    ez = np.cross(ex, ey)
    ez /= np.linalg.norm(ez, axis=1, keepdims=True)
    basis = np.stack((ex, np.cross(ez, ex), ez), axis=-1)
    frame = np.minimum(np.arange(len(rows)), n-1)
    local = (rows - centers[frame, None]) @ basis[frame]
    assert abs(local[:n,:,2]).max() < .00001 and local[n:,:,2].min() > 0
    assert np.linalg.norm(local[n:],axis=-1).max() < .269
    return save(np.rint(local * 100000), '<i2')


def base(o):
    me = o.data
    name = o.name.split(' •')[0] if not o.name.startswith('FX') else o.name.split(' • ')[1]
    objects[name] = o
    if o.modifiers and not name.startswith('Forearm'):
        weights[name] = stencil(me)
    p = bind[name] = points(name)
    assert len(p) < 65536 and np.abs(p).max() < 4
    m = parts[name] = dict(parent=o.parent.name, xyz=save(np.rint(p*8100), '<i2'), groups=[])
    arm = name.startswith('Forearm.')
    if arm:
        assert me.materials[0].name.startswith('Ivory')
        m['section'] = arm_sections(p)
    me.calc_loop_triangles()
    ts = me.loop_triangles
    ids = column(ts, 'material_index', dtype=np.int32)
    tri = column(ts, 'vertices', 3, np.int32)
    for i, mat in enumerate(me.materials):
        if np.any(ids == i):
            m['groups'].append(['Ivory' if arm else mat.name, save(tri[ids == i], '<u2')])
    if me.uv_layers:
        # A wrapped last column is reconstructed in the viewer.
        uv = np.zeros((len(p), 2), dtype='f')
        loop = column(me.loops, 'vertex_index', dtype=np.int32)
        yarn = column(me.uv_layers.active.data, 'uv', 2)
        uv[loop] = yarn
        np.minimum.at(uv, loop, yarn)
        m.update(uv=save(np.rint(uv*8000), '<u2'), width=float(yarn[:, 0].max()))
    if arm or me.materials[0].name == 'Ivory':
        for attr in ['nap', 'cleft', 'lid_l', 'lid_r', 'concha']:
            if attr in me.attributes:
                v = column(me.attributes[attr].data, 'value')
                if arm and attr == 'cleft':
                    assert v.max() <= .133  # broad dome valleys only
                if arm and attr == 'nap':
                    assert v[arms.RINGS*arms.SIDES:].min() > .999
                m[attr] = save(np.rint(v.clip(0,1)*255), 'u1')
    print(name, o.parent.name, len(p), len(ts), flush=True)


def delta(name, origin=None):
    # Run-length sparse xyz deltas on the shared topology. Blinks need only the
    # two socket patches, including the moving cornea and its two catchlights.
    p = points(name)
    d = np.rint((p - (bind[name] if origin is None else origin)) * 16384).astype('<i2')
    changed = np.any(d != 0, axis=1)
    if not changed.any():
        return None
    runs = np.flatnonzero(np.diff(np.r_[False, changed, False]))
    return [save(runs, '<u2'), save(d[changed], '<i2')]


# A exposes the hidden seams and ear strokes. The sculpt itself is shared.
look.set_look('A')
cha.set_pose()
cha.set_expression()
bpy.context.view_layer.update()
for obj in D:
    if obj.type == 'MESH' and obj.parent and obj.parent.name.startswith(('CHA', 'Head', 'Tail', 'Shoulder')):
        base(obj)

assert all('section' in parts['Forearm.'+tag] for tag in 'lr')
rig = {parent: list(D[parent]['bind']) for parent in sorted({m['parent'] for m in parts.values()})}
axis = body.upper(1, 1, 0, 0) - body.shoulder(1)
start = arms.shoulder(1)
rig['headOffset'] = [v-b for v,b in zip(D['Head'].location, rig['Head'])]
rig['arm'] = dict(start=list(start), socket=list(arms.socket(1)), roll=list(arms.shoulder(1,1)-start), length=arms.LENGTH,
                  axis=list(axis), rings=arms.RINGS, sides=arms.SIDES, dome=arms.DOME)
print('bind', rig, flush=True)

sockets = ['Bun', 'Eye.l', 'Eye.r']
animate = sockets + ['Tongue', 'Philtrum & brows', 'Tear film & drops']
for key, portrait in cha.PORTRAITS.items():
    p = cha.set_expression(key)
    special = next((flag for flag in ('squeeze','stars','hearts','spin','sweat','rivers','stress') if p[flag]), None)
    data = faces[key] = dict(label=portrait[0], head=portrait[1:], blush=p['blush'], fx=special,
                             brow=bool(p['brow_l'] or p['brow_r']),
                             blink=[p['blink_l'], p['blink_r']], layers=[])
    for prop, material in [('mouth', 'Petal'), ('wet', 'Corneal catch')]:
        data[prop] = 1-bpy.data.materials[material].node_tree.nodes['Quiet'].inputs[1].default_value
    if not objects['twinkle'].hide_render:
        data['flash'] = delta('twinkle')
    if special:
        data['effect'] = delta(special)
    if p['tear']:
        data['tear'] = True
    covered = special in ('squeeze','hearts','spin')
    if not covered:
        cha.set_expression(key, blink_l=0, blink_r=0)
    data['face'] = {name: delta(name) for name in animate}
    # Interpolate neighbour samples in blink space, not between expression ends.
    if not covered:
        open_eye = {name: points(name) for name in sockets}
        for x in (.25,.5,.75,1):
            cha.set_expression(key, blink_l=x, blink_r=x)
            data['layers'].append({name: delta(name, open_eye[name]) for name in sockets})
    print(key, len(buf), flush=True)

for angle in range(-60, 91, 10):
    body.trousers({side: (angle, min(9, abs(angle)*.17)) for side in ['l','r']})
    feet[angle] = delta('Hip')
header = json.dumps(dict(parts=parts, faces=faces, feet=feet, rig=rig), ensure_ascii=False, separators=(',',':')).encode()
blob = zlib.compress(struct.pack('<I', len(header)) + header + (b' ' if len(header)%2 else b'') + buf, 9)
out.parent.mkdir(exist_ok=True, parents=True)
out.write_bytes(blob)
print('Saved', out, len(blob), flush=True)
