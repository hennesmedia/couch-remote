# Handheld remote: turns the current model into one small file for the "try it" web page. Run after build_remote.py.
# blender -b --factory-startup --python export_viewer.py
import os as _os; HERE = _os.path.dirname(_os.path.abspath(__file__)); REPO = _os.path.dirname(_os.path.dirname(HERE))
import bpy, math
from mathutils import Matrix
R = REPO
bpy.ops.wm.open_mainfile(filepath=R + r"\cad\models\handheld-remote-stand-v1.blend")
S = bpy.context.scene
STAND = ("Stand", "Plug clamp", "Cable")
for o in S.objects:                                        # the file has the remote standing up; lay it back down, the page stands it up itself
    if not o.name.startswith(STAND): o.matrix_world = Matrix.Identity(4)
bpy.context.view_layer.update()
def pick(*o):
    bpy.ops.object.select_all(action='DESELECT')
    for x in o: x.select_set(True)
    bpy.context.view_layer.objects.active = o[0]
for o in list(S.objects):
    if o.type == 'FONT': pick(o); bpy.ops.object.convert(target='MESH')
VOLB = ("VolDown", "VolUp"); LOW = ("Previous", "Play", "Next"); ARR = ("Up", "Down", "Left", "Right")
def group(n):
    if n.startswith("Icon mark"): return "cap_Power"
    if n.startswith(("Icon ", "Vicon ")): k = n.split(" ")[1]; return "cap_Cross" if k in ARR else "cap_" + k
    if n.startswith("Stand bar") or n.startswith("Plug clamp"): return "standclamp"
    if n.startswith("Stand"): return "stand"
    if n.startswith("Cable"): return "cable"
    if n == "Cross pad": return "cap_Cross"
    if n.startswith("Cap "): return "cap_" + n[4:]
    if n.startswith(("Resistor Vol", "Resistor Play")): return "boardA"
    if n.startswith(("Switch", "Plunger", "Leg", "Resistor")):
        k = n.split(" ")[1]; return "volboard" if k in VOLB else "boardB" if k in LOW else "boardA"
    return {"Case bottom": "bottom", "Case top": "top", "Battery lid": "lid", "Battery": "battery", "Feather ESP32-S3": "feather",
            "Motion sensor": "sensor", "Motion chip": "sensor", "Volume board": "volboard", "Button board A": "boardA", "Button board B": "boardB"}[n]
groups = {}
for o in list(S.objects):
    if o.type != 'MESH': continue
    if o.name == "Feather ESP32-S3":                       # fewer triangles, so it opens fast on a phone
        m = o.modifiers.new("d", 'DECIMATE'); m.ratio = .45; pick(o); bpy.ops.object.modifier_apply(modifier="d")
    if len(o.data.polygons) > 3000 and o.name.startswith(('Case', 'Stand')): m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .5; pick(o); bpy.ops.object.modifier_apply(modifier='d')
    if o.name.startswith(('Icon', 'Vicon', 'Leg', 'Resistor')) and len(o.data.polygons) > 900: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .4; pick(o); bpy.ops.object.modifier_apply(modifier='d')
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28)); groups.setdefault(group(o.name), []).append(o)
for g, os_ in groups.items():
    pick(*os_); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(os_) > 1: bpy.ops.object.join()
    bpy.context.view_layer.objects.active.name = g
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=R + r"\viewer\remote.glb", export_format='GLB', export_yup=False, export_apply=True, export_texcoords=False)
print("GROUPS", sorted(o.name for o in S.objects if o.type == 'MESH'), sum(len(o.data.polygons) for o in S.objects if o.type == 'MESH'))
