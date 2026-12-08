"""Blender (Cycles) product renders. Run by render.py:

  blender -b --factory-startup -P blender_scene.py -- <scene.json>

scene.json: meshes (npz paths), boxes, cylinders, materials and views; coordinates in mm, use orientation.
Each view is written as an RGBA PNG (transparent background with a shadow catcher); render.py composes them.
"""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector

S = 0.001                                   # mm -> m
spec = json.load(open(sys.argv[sys.argv.index('--') + 1]))

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ---------------------------------------------------------------------------- materials
MATS = {}


def material(name, color, rough=0.5, metal=0.0, coat=0.0, spec_=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    for k in ('Coat Weight', 'Clearcoat'):
        if k in p.inputs:
            p.inputs[k].default_value = coat
            break
    for k in ('Specular IOR Level', 'Specular'):
        if k in p.inputs:
            p.inputs[k].default_value = spec_
            break
    MATS[name] = m
    return m


for name, kw in spec['materials'].items():
    material(name, **kw)


def link(ob, mat, smooth_deg=None):
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(MATS[mat])
    me = ob.data
    if smooth_deg:
        try:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(smooth_deg))
        except Exception:
            for p in me.polygons:
                p.use_smooth = True
    return ob


def mesh_obj(name, V, F, mat, smooth_deg=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(V) * S).tolist(), [], np.asarray(F).tolist())
    me.update(calc_edges=True)
    return link(bpy.data.objects.new(name, me), mat, smooth_deg)


def bevel(ob, w_mm, seg=3):
    m = ob.modifiers.new('bevel', 'BEVEL')
    m.width = w_mm * S
    m.segments = seg
    m.limit_method = 'ANGLE'
    return ob


def box_obj(name, b, mat, bev=0.6):
    x0, x1, y0, y1, z0, z1 = b
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c * S for c in v) for v in V], [], F)
    ob = link(bpy.data.objects.new(name, me), mat)
    return bevel(ob, bev) if bev else ob


def cyl_obj(name, c, axis, d, length, mat, n=48, bev=0.3):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=d / 2 * S, depth=length * S)
    ob = bpy.context.active_object
    ob.name = name
    if axis == 'y':
        ob.rotation_euler = (math.pi / 2, 0, 0)
    elif axis == 'x':
        ob.rotation_euler = (0, math.pi / 2, 0)
    ob.location = Vector(c) * S
    ob.data.materials.append(MATS[mat])
    for p in ob.data.polygons:
        p.use_smooth = True
    return bevel(ob, bev, 2) if bev else ob


for m in spec.get('meshes', []):
    z = np.load(m['npz'])
    mesh_obj(m['name'], z['V'], z['F'], m['mat'], m.get('smooth', 30))
for b in spec.get('boxes', []):
    box_obj(b['name'], b['b'], b['mat'], b.get('bevel', 0.6))
for c in spec.get('cylinders', []):
    cyl_obj(c['name'], c['c'], c['axis'], c['d'], c['l'], c['mat'], bev=c.get('bevel', 0.3))

# ---------------------------------------------------------------------------- stage
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.085, 0.085, 0))
ground = bpy.context.active_object
ground.is_shadow_catcher = True

world = bpy.data.worlds.new('world')
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.92, 0.93, 0.95, 1)
bg.inputs['Strength'].default_value = 0.35


def area_light(name, loc, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(ob)
    ob.location = loc
    d = Vector((0.085, 0.085, 0.06)) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


target = bpy.data.objects.new('target', None)
scn.collection.objects.link(target)
cam_data = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
tr = cam.constraints.new('TRACK_TO')
tr.target = target
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'

scn.render.engine = 'CYCLES'
scn.cycles.samples = spec.get('samples', 128)
scn.cycles.use_denoising = True
scn.render.film_transparent = True
scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGBA'
try:
    scn.view_settings.view_transform = 'AgX'
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev
                scn.cycles.device = 'GPU'
                break
        except Exception:
            continue
except Exception:
    pass
print('cycles device:', scn.cycles.device, flush=True)

for v in spec['views']:
    for ob in [o for o in scn.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(ob)
    c = Vector(v['target']) * S
    target.location = c
    el, az = math.radians(v['el']), math.radians(v['az'])
    dirv = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam_data.lens = v.get('lens', 70)
    cam_data.sensor_width = 36
    rx, ry = v.get('res', (1400, 1100))
    fov = 2 * math.atan(18 / cam_data.lens * min(1.0, ry / rx))       # the narrower of the two
    dist = v['radius'] * S / math.sin(fov / 2) * v.get('zoom', 0.85)
    cam.location = c + dirv * dist
    cam_data.clip_start = 0.01
    cam_data.clip_end = 20
    # key from the camera side, up and to the left; fill opposite; rim behind
    side = Vector((-dirv.y, dirv.x, 0)).normalized()
    area_light('key', c + (dirv * 0.55 + side * 0.45 + Vector((0, 0, 0.75))) * 1.0, 0.6, 14)
    area_light('fill', c + (dirv * 0.6 - side * 0.7 + Vector((0, 0, 0.25))) * 1.0, 0.9, 5, (0.92, 0.96, 1.0))
    area_light('rim', c + (-dirv * 0.7 + Vector((0, 0, 0.6))) * 1.0, 0.5, 12)
    for ob in scn.objects:
        if ob.type == 'MESH' and ob.name != ground.name and not ob.name.startswith('clipper'):
            ob.hide_render = ob.name.split('.')[0] not in v['show']
    clip_mods = []
    if v.get('clip'):            # section view: keep only what lies inside the box
        x0, x1, y0, y1, z0, z1 = v['clip']
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        cutter = bpy.context.active_object
        cutter.name = 'clipper'
        cutter.scale = ((x1 - x0) * S, (y1 - y0) * S, (z1 - z0) * S)
        cutter.location = ((x0 + x1) / 2 * S, (y0 + y1) / 2 * S, (z0 + z1) / 2 * S)
        cutter.hide_render = True
        for ob in scn.objects:
            if ob.type == 'MESH' and not ob.hide_render and ob.name != ground.name and ob != cutter:
                m = ob.modifiers.new('clip', 'BOOLEAN')
                m.operation = 'INTERSECT'
                m.object = cutter
                clip_mods.append((ob, m))
    scn.render.resolution_x, scn.render.resolution_y = v.get('res', (1400, 1100))
    scn.render.filepath = v['out']
    bpy.ops.render.render(write_still=True)
    print('wrote', v['out'], flush=True)
    for ob, m in clip_mods:
        ob.modifiers.remove(m)
    for ob in [o for o in scn.objects if o.name.startswith('clipper')]:
        bpy.data.objects.remove(ob)
