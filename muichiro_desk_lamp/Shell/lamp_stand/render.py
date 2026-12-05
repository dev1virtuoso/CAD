"""Blender preview renderer for the lamp stand.

blender -b --factory-startup -P render.py -- out.png [opts]
opts: --res 900x1200 --angle 35 --elev 12 --samples 48 --dir parts
      --bg studio|soft --zoom 1.0 --floor 1 --transparent
"""
import bpy, sys, os, math, glob
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else "preview.png"


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


res = arg("--res", "900x1200").split("x")
W, H = int(res[0]), int(res[1])
angle = float(arg("--angle", "34"))
elev = float(arg("--elev", "14"))
samples = int(arg("--samples", "48"))
bg = arg("--bg", "studio")
zoom = float(arg("--zoom", "1.0"))
d = arg("--dir", os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts"))
transparent = "--transparent" in argv

bpy.ops.wm.read_factory_settings(use_empty=True)

COLORS = {
    "frame": ((0.045, 0.105, 0.125, 1), 0.42, 0.0),
    "base": ((0.78, 0.755, 0.70, 1), 0.42, 0.0),
    "stem": ((0.78, 0.755, 0.70, 1), 0.42, 0.0),
    "panel": ((0.02, 0.02, 0.022, 1), 0.30, 0.0),
}
objs = []
for f in sorted(glob.glob(os.path.join(d, "*.stl"))):
    bpy.ops.wm.stl_import(filepath=f)
    ob = bpy.context.selected_objects[0]
    key = os.path.splitext(os.path.basename(f))[0].split(".")[0].split("_")[0].lower()
    col, rough, metal = COLORS.get(key, ((0.82, 0.80, 0.76, 1), 0.4, 0.0))
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    ob.data.materials.append(m)
    objs.append(ob)

lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
for ob in objs:
    for v in ob.bound_box:
        w = ob.matrix_world @ Vector(v)
        lo = Vector((min(lo[i], w[i]) for i in range(3)))
        hi = Vector((max(hi[i], w[i]) for i in range(3)))
center = (lo + hi) / 2
size = hi - lo
print("BOUNDS", tuple(round(x, 1) for x in lo), tuple(round(x, 1) for x in hi))

# studio floor + curved backdrop
if bg == "studio":
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(center.x, center.y - 300, lo.z))
    g = bpy.context.object
    gm = bpy.data.materials.new("Ground")
    gm.use_nodes = True
    gb = gm.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.36, 0.35, 0.33, 1)
    gb.inputs["Roughness"].default_value = 0.62
    g.data.materials.append(gm)

world = bpy.data.worlds.new("W")
bpy.context.scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes["Background"]
wn.inputs[0].default_value = (0.28, 0.30, 0.32, 1) if bg == "studio" else (0.9, 0.89, 0.87, 1)
wn.inputs[1].default_value = 0.55

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam_data.lens = 85
radius = max(size) * 1.05
dist = radius * 2.75 / zoom
a, e = math.radians(angle), math.radians(elev)
cam.location = center + Vector((dist * math.sin(a) * math.cos(e),
                                dist * math.cos(a) * math.cos(e),
                                dist * math.sin(e)))
cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, energy, size_m, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size_m
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(o)
    o.location = center + Vector(loc)
    o.rotation_euler = (center - o.location).to_track_quat('-Z', 'Y').to_euler()


s = (radius / 180.0) ** 2
area("Key", (radius * 1.3, -radius * 1.7, radius * 1.9), 1600 * s, radius * 0.9, (1.0, 0.94, 0.86))
area("Fill", (-radius * 2.1, -radius * 1.4, radius * 0.7), 380 * s, radius * 1.6, (0.80, 0.90, 1.0))
area("Rim", (-radius * 0.4, radius * 2.0, radius * 1.5), 700 * s, radius * 0.8, (0.86, 0.95, 1.0))

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples = samples
scene.eevee.use_raytracing = True
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.film_transparent = transparent
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("WROTE", out)
