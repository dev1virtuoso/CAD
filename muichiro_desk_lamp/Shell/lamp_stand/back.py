"""Hero render: lamp stand + PCB art panel."""
import bpy, math, os
from mathutils import Vector, Matrix

BASE = "/Users/carsonwu/Developer/env/dsh/test/lamp_stand"
OUT = os.path.join(BASE, "back.png")
ART = "/tmp/pcb_art.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials
def principled(name, color, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

bone = principled("Bone", (0.62, 0.585, 0.52), 0.52)
bone.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.35
teal = principled("Teal", (0.016, 0.055, 0.065), 0.42)
teal.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.35

# ---------- stand
bpy.ops.wm.stl_import(filepath=os.path.join(BASE, "MistMoon_stand.stl"))
stand = bpy.context.selected_objects[0]
stand.data.materials.append(bone)
stand.data.materials.append(teal)
for poly in stand.data.polygons:
    c = sum((stand.data.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
    poly.material_index = 1 if c.z > 88.0 else 0

# ---------- panel (PCB art)
bpy.ops.mesh.primitive_plane_add(size=1)
panel = bpy.context.object

# frame local (flat) front of board at z=14.65, then R_x(-78), then translate (0,-18,132)
rot = Matrix.Rotation(math.radians(-78), 4, 'X')
loc = Vector((0, -18, 132))
M = Matrix.Translation(loc) @ rot @ Matrix.Translation(Vector((0, -0.155, 14.71)))
panel.matrix_world = M @ Matrix.Diagonal((58.293, 70.688, 1, 1)).to_4x4()
# plane default normal +Z -> rotated to frame front normal
mat = bpy.data.materials.new("PCB")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(ART)
tex.extension = 'CLIP'
tex.interpolation = 'Cubic'
mapping = nt.nodes.new("ShaderNodeMapping")
mapping.inputs["Scale"].default_value = (1, -1, 1)
mapping.inputs["Location"].default_value = (0, 1, 0)
uv = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(tex.outputs["Color"], bsdf.inputs["Roughness"])
bsdf.inputs["Metallic"].default_value = 0.62
bsdf.inputs["Roughness"].default_value = 0.28
panel.data.materials.append(mat)

# ---------- studio
bpy.ops.mesh.primitive_plane_add(size=8000, location=(0, 260, -0.2))
floor = bpy.context.object
floor.data.materials.append(principled("Floor", (0.13, 0.125, 0.118), 0.55))

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.045, 0.055, 0.062, 1)
bg.inputs[1].default_value = 0.18

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 95
target = Vector((0, 0, 104))
cam.location = Vector((150, -560, 330))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, energy, size, color):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (target - o.location).to_track_quat('-Z', 'Y').to_euler()


area("Key", (-320, 360, 480), 5.0e6, 150, (1.0, 0.93, 0.85))
area("Fill", (430, 280, 180), 1.8e6, 180, (0.72, 0.85, 1.0))
area("Rim", (140, -340, 400), 2.6e6, 120, (0.75, 0.92, 1.0))
area("Kick", (10, 380, 60), 6e5, 140, (1.0, 0.85, 0.7))

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6


scene.render.resolution_x = 1100
scene.render.resolution_y = 1400
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
