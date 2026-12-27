# Handheld remote: builds the case and insides to scale, checks nothing overlaps, renders pictures.
# blender -b --factory-startup --python build_remote.py -- [--no-render]
# Units: 1 Blender unit = 1 mm. X = width (0 = middle), Y = length (0 = tail, USB end), Z = up (0 = back of case).
import os as _os; HERE = _os.path.dirname(_os.path.abspath(__file__)); REPO = _os.path.dirname(_os.path.dirname(HERE))
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, HERE)
import remote_shape as sh
from bpy_extras.object_utils import world_to_camera_view

ROOT = REPO
VER = "v2"
RENDER = "--no-render" not in sys.argv

# ---------- sizes (mm) ----------
L, SPLIT = sh.L, sh.SPLIT             # length, and where the halves meet (shape file)
T = 2.4                              # wall, chosen here
W = 2*max(sh.dims(y/2)[0] for y in range(1, int(2*L))); H = max(sh.top_z(0, y/2) for y in range(1, int(2*L))); LOW = min(sh.bot_z(0, y/2) for y in range(1, int(2*L)))
FEATHER_Z = 5.0                      # underside of the board
FX_LEFT, FY = -11.43, 5.3            # Feather in the middle, so the charging hole is too
SENSOR = (22.86, 12.7, 1.6)          # SparkFun board file (thickness: guess)
SX, SY, SZ = -11.43, 133.2, 10.0     # motion sensor lies across the head
BAT = (34.0, 62.0, 5.0); BY = 69.0; BZ = 3.0   # maker
LID_Z = 9.6
PCB_Z, PCB_T = 14.6, 1.6
SW_BODY, SW_TOTAL = 3.4, 4.3         # Omron
P = 2.54
NAV_Y = 71.5; OK_Y = NAV_Y + 12 * P; MED_Y = NAV_Y - 14.0
D = 4 * P                            # arrows sit this far from OK, under one cross-shaped cap
N = 5 * P                            # spacing of the 3-across rows
BUTTONS = [  # name, x, y, cap radius, board
    ("Up", 0, OK_Y + D, 5.5, "A"), ("Down", 0, OK_Y - D, 5.5, "A"), ("Left", -D, OK_Y, 5.5, "A"),
    ("Right", D, OK_Y, 5.5, "A"), ("OK", 0, OK_Y, 5.2, "A"),
    ("Power", 0, OK_Y + 10 * P, 6.2, "A"),
    ("Back", -N, NAV_Y, 5.0, "A"), ("Home", 0, NAV_Y, 5.0, "A"), ("Menu", N, NAV_Y, 5.0, "A"),
    ("Previous", -N, MED_Y, 4.8, "B"), ("Play", 0, MED_Y, 5.5, "B"), ("Next", N, MED_Y, 4.8, "B")]
# volume is on the right side: two clickers on a small upright board, pressed from the side
VY = 86.8; VOL = [("VolDown", VY - 2 * P), ("VolUp", VY + 2 * P)]; VZ = 15.7   # places along the side, height from the back
IXV = min(sh.side_x(y, VZ) for y in (VY-10, VY, VY+10)) - T - .05     # inside of the wall there
VX = IXV - SW_TOTAL - 1.0                                       # outer face of the upright board
ICON = {"Power": "", "Up": "❯", "Down": "❯", "Left": "❯", "Right": "❯", "OK": "OK", "Back": "↩", "Home": "⌂",
        "Menu": "≡", "Previous": "|◀", "Play": "▶||", "Next": "▶|", "VolDown": "–", "VolUp": "+"}
BOARDS = {"A": (65.0, 132.6, 20.0), "B": (51.9, 63.0, 18.0)}   # Y range, half width
POSTS = [(-15.8, 29.0), (15.8, 29.0)]
HEAD = [(SX+2.54, SY+6.35), (SX+20.32, SY+6.35)]      # the two head screws go through the sensor board's own mounting holes
CROSS = sh.melt(sh.rbox(16.5, 6.0, 5.0), sh.rbox(6.0, 16.5, 5.0), 5.0)      # soft one-piece cross
PROUD = 1.2                          # how far buttons stand out
def skin_top(x, y): return sh.top_z(x, y) + PROUD
def dish(x, y): return skin_top(x, y) - 1.0*max(0, 1-(math.hypot(x, y-OK_Y)/16.5)**2)      # the cross is hollowed for the thumb
def ok_top(x, y): return dish(x, y) + .5
PY, PR, PE, DOME = OK_Y + 10*P, 6.2, 2.0, 1.4                                              # Power button: middle, radius, edge rounding, extra height in the middle
def dome(x, y): return skin_top(x, y) + DOME*max(0, 1-(math.hypot(x, y-PY)/PR)**2)
FACE = {n: (dome if n == "Power" else dish if n in ("Up", "Down", "Left", "Right") else ok_top if n == "OK" else skin_top) for n, *_ in BUTTONS}
CEIL, LIP = 21.95, .9                # the lips stop here (0.4 above them); lip width of the round buttons
G = 0.1                              # small gap so touching parts don't count as overlapping

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 0.001
LAYER = {}

def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m
M = dict(case=mat("case", (.016, .017, .019), 0, .42), caps=mat("caps", (.030, .031, .034), 0, .38), brass=mat("plunger", (.75, .48, .16), .9, .3),
         pcb=mat("pcb", (.02, .16, .09)), feather=mat("feather", (.02, .03, .10)), perf=mat("perf", (.55, .33, .10)),
         bat=mat("battery", (.25, .30, .40), .2, .35), red=mat("sensor", (.55, .03, .03)), black=mat("black", (.015, .015, .015)),
         steel=mat("steel", (.7, .7, .72), 1, .3), res=mat("resistor", (.70, .52, .30)), lid=mat("lid", (.10, .32, .45)),
         ink=mat("ink", (.020, .42, .050), 0, .4), chip=mat("chip", (.02, .02, .02), 0, .3))

def add(name, bm, material, layer):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    me.materials.append(M[material]); LAYER[name] = layer
    return o
def box_bm(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)) @
                        Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)), verts=bm.verts)
    return bm
def cyl_bm(x, y, z0, z1, r, seg=48, axis='Z', twist=0):                         # twist: degrees, keeps corners off the case's middle seam
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1-z0)
    rot = {'X': Matrix.Rotation(math.pi/2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi/2, 4, 'X'), 'Z': Matrix.Identity(4)}[axis]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, (z0+z1)/2)) @ rot @ Matrix.Rotation(math.radians(twist), 4, 'Z'), verts=bm.verts)
    return bm
def rounded(x0, x1, y0, y1, z0, z1, r, seg=10, bevel=0, bevel_top=True):
    pts = []
    for cx, cy, a in ((x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180), (x1-r, y0+r, 270)):
        for i in range(seg+1):
            t = math.radians(a + 90*i/seg); pts.append((cx + r*math.cos(t), cy + r*math.sin(t)))
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, z1-z0), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        zt = z1 if bevel_top else z0
        e = [e for e in bm.edges if all(abs(v.co.z-zt) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=e, offset=bevel, segments=12, profile=.5, affect='EDGES')
    return bm
def boolean(target, tools, op):
    for bm in tools:
        me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free()
        t = bpy.data.objects.new("t", me); scene.collection.objects.link(t)
        m = target.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = t
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(target.evaluated_get(dg)); target.modifiers.clear()
        old = target.data; target.data = new; bpy.data.meshes.remove(old)
        bpy.data.objects.remove(t)

def trim(items, skin):                                                           # nothing pokes through the curved outside
    out = []
    for b in items:
        o = add("trim", b, "case", "tmp"); boolean(o, [skin()], 'INTERSECT')
        n = bmesh.new(); n.from_mesh(o.data); out.append(n); bpy.data.objects.remove(o); LAYER.pop("trim")
    return out
def open_edges(name):                                                            # 0 = a sealed solid that can be printed
    n = bmesh.new(); n.from_mesh(bpy.data.objects[name].data); bmesh.ops.remove_doubles(n, verts=n.verts, dist=1e-4)
    k = sum(not e.is_manifold for e in n.edges); v = n.calc_volume(); n.free(); return k, round(v/1000, 1)
# ---------- case, bottom ----------
bot = add("Case bottom", sh.solid(-1), "case", "bottom")
boolean(bot, [sh.solid(-1, T, 1)], 'DIFFERENCE')
SEAT = {p: max(sh.bot_z(p[0]+dx, p[1]+dy) for dx in (-2.6, 2.6) for dy in (-2.6, 2.6)) + 1.6 for p in POSTS+HEAD}      # screw heads sit just under the curved back
adds = [cyl_bm(x, y, -3, SPLIT-G, 3.0) for x, y in POSTS] + [cyl_bm(x, y, -3, SEAT[x, y]+1.6, 3.9) for x, y in POSTS+HEAD]
for y0, y1, x0 in ((52.5, 62.0, 16.7), (67.3, 76.5, 19.0), (98, 112, 19.0), (120, 129.5, 19.0)):       # ledges the button boards sit on
    for s in (-1, 1):
        adds.append(box_bm(*sorted((s*x0, s*30)), y0, y1, -3, PCB_Z-G))
bw = BAT[0]/2 + .6                                                             # battery pocket
adds += [box_bm(-bw-1.2, -bw, BY-1.8, BY+BAT[1]+1.0, -3, LID_Z-G), box_bm(bw, bw+1.2, BY-1.8, BY+BAT[1]+1.0, -3, LID_Z-G),
         box_bm(-bw-1.2, -8, BY-1.8, BY-.6, -3, LID_Z-G), box_bm(-2, bw+1.2, BY-1.8, BY-.6, -3, LID_Z-G),
         box_bm(-bw-1.2, bw+1.2, BY+BAT[1]+.4, BY+BAT[1]+1.4, -3, LID_Z-G)]
adds += [box_bm(-bw+.2+i*11.4-.6, -bw+.2+i*11.4+.6, BY+2, BY+BAT[1]-2, -3, BZ-G) for i in range(4)]      # low rails: the back is curved, the battery is flat
def feather_pt(bx, by): return FX_LEFT + 22.86 - by, FY + bx       # board file -> case (turned a quarter)
for bx, by, pin in ((2.54, 2.54, 1.0), (2.54, 20.32, 1.0), (48.26, 1.8415, .85), (48.26, 20.955, .85)):
    x, y = feather_pt(bx, by)
    adds += [cyl_bm(x, y, -3, FEATHER_Z-G, 1.7), cyl_bm(x, y, -3, FEATHER_Z+1.45, pin)]
adds += [cyl_bm(x, y, -3, SZ-G, 3.0) for x, y in HEAD]
adds += [box_bm(*sorted((s*3.0, s*8.0)), FY+50.8+.15, FY+50.8+3.2, -3, FEATHER_Z+1.4) for s in (-1, 1)]      # stops behind the far edge: they take the push of the plug
PORT_Z = FEATHER_Z + 3.2; FACE_Y = FY - 1.08                                    # middle of the charging port, and its front (maker model)
adds.append(box_bm(-9.5, 9.5, 1, FY-.35, -3, 13.7))                              # solid nose around the port
boolean(bot, trim(adds, lambda: sh.solid(-1, .3, 3)), 'UNION')
def side_bar(y0, y1, hz, x0, x1, rad, bevel=0):                                  # rounded bar pointing out of the right side
    bm = rounded(-hz, hz, y0, y1, 0, x1-x0, rad, bevel=bevel)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x0, 0, VZ)) @ Matrix.Rotation(math.pi/2, 4, 'Y'), verts=bm.verts); return bm
usb_x, _ = feather_pt(0, 11.43)
ring = sh.outline(1.2, SPLIT-1.7, SPLIT+1)                                       # step that locates the top half
cuts = []
step = add("step", ring, "case", "tmp"); boolean(step, [sh.outline(T+.6, SPLIT-3, SPLIT+3)], 'DIFFERENCE')
bm = bmesh.new(); bm.from_mesh(step.data); cuts.append(bm); bpy.data.objects.remove(step); LAYER.pop("step")
cuts += [cyl_bm(x, y, -4, SPLIT+1, 1.4) for x, y in POSTS+HEAD] + [cyl_bm(x, y, -4, SEAT[x, y], 2.6) for x, y in POSTS+HEAD]
def stand_up(bm, y): bmesh.ops.transform(bm, matrix=Matrix.Translation((usb_x, y, PORT_Z)) @ Matrix.Rotation(math.pi/2, 4, 'X'), verts=bm.verts); return bm   # drawn flat, z -> toward the tail
def pill(a, b, z0, z1): return sh.prism(sh.ring(sh.rbox(a, b, b-.001), 0, 96), z0, z1)
def port_mouth():                                                                # smooth charging hole: straight sides for the plug, then a soft flared lip
    HW, HH, FL = 6.75, 3.7, .9; bm = bmesh.new(); rows = []; y_in = FACE_Y - .35; y_lip = 2.0      # y_lip: where the flare starts
    prof = [(0, y_in)] + [(FL*(1-math.cos(a*math.pi/16)), y_lip - FL*math.sin(a*math.pi/16)) for a in range(0, 9)] + [(FL+.02, -2)]
    for g, y in prof: rows.append([bm.verts.new((usb_x+x, y, PORT_Z+z)) for x, z in sh.ring(sh.rbox(HW+g, HH+g, HH+g-.001), 0, 96)])
    for a, b in zip(rows, rows[1:]):
        for i in range(96): bm.faces.new((a[i], a[(i+1) % 96], b[(i+1) % 96], b[i]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
cuts.append(box_bm(-11.75, 11.75, FY-.25, FY+4, FEATHER_Z-G+.01, 13.3))                    # room for the board's front edge
cuts.append(port_mouth())
cuts.append(stand_up(pill(4.8, 1.95, -6, 6), 3))                                 # snug slot the metal port pokes into
def vol_slot(): return side_bar(VOL[0][1]-4.75, VOL[1][1]+4.75, 3.25, IXV-1, W/2+4, 2.9)
cuts.append(vol_slot())                                                          # one long opening for the volume bar
boolean(bot, cuts, 'DIFFERENCE')

# ---------- case, top ----------
ARROWS = {"Up": 90, "Down": -90, "Left": 180, "Right": 0}
def shift(pts, x, y): return [(a+x, b+y) for a, b in pts]
def plug(f, x, y, level, z0, z1): return sh.prism(shift(sh.ring(f, level), x, y), z0, z1)
top = add("Case top", sh.solid(1), "case", "top")
boolean(top, [sh.solid(1, T, 1), box_bm(-40, 40, -5, L+5, SPLIT-2, SPLIT+G)], 'DIFFERENCE')
adds = [cyl_bm(x, y, SPLIT+G, H-1, 3.5) for x, y in POSTS] + [cyl_bm(x, y, SZ+SENSOR[2]+G, H-1, 3.5) for x, y in HEAD]
for y0, sides, x0 in ((52.2, (-1, 1), 16.7), (61.2, (-1, 1), 16.7), (74, (-1, 1), 18.7), (93, (-1,), 18.7), (99, (1,), 18.7), (116, (-1, 1), 18.7), (127.5, (-1, 1), 18.7)):   # ribs that hold the boards down
    for s in sides: adds.append(box_bm(*sorted((s*x0, s*30)), y0, y0+1.6, PCB_Z+PCB_T+G, 21.5))
BT, CAN = FEATHER_Z+1.57, FEATHER_Z+4.12                                         # top of the board, top of its metal can (maker model)
adds += [cyl_bm(s*8.89, FY+2.54, BT+.15, H-1, 1.95) for s in (-1, 1)] + [box_bm(-6, 6, 40, 41.8, CAN+.2, H-1), box_bm(-.9, .9, 37.5, 46, CAN+.2, H-1)]      # pillars and a cross-shaped pad that keep the Wi-Fi board down
adds += [box_bm(VX-2.8, VX+1.3, 78.5, 94, 19.6, H), box_bm(VX-2.8, VX-1.7, 78.5, 94, 19.25, 20.3)]   # hook that holds the volume board, and the battery cover, down
adds += [cyl_bm(x, y, CEIL-.3, H+2, r+2.6, 96, twist=.7) for n, x, y, r, _ in BUTTONS if n not in ARROWS and n != "OK"] + [plug(CROSS, 0, OK_Y, 2.9, CEIL-.3, H+2)]      # ceiling the button lips stop against
tongue = add("tongue", sh.outline(1.4, SPLIT-1.5, SPLIT+.6), "case", "tmp")
boolean(tongue, [sh.outline(T-.02, SPLIT-3, SPLIT+3)], 'DIFFERENCE')
bm = bmesh.new(); bm.from_mesh(tongue.data); adds.append(bm); bpy.data.objects.remove(tongue); LAYER.pop("tongue")
boolean(top, trim(adds, lambda: sh.solid(1, .3, 6)), 'UNION')
cuts = [cyl_bm(x, y, 18, H+3, r+.35, 96, twist=1.9) for n, x, y, r, _ in BUTTONS if n not in ARROWS] + [cyl_bm(x, y, SPLIT-6, 21.7, 1.75) for x, y in POSTS+HEAD]
cuts += [cyl_bm(x, y, 18, CEIL, r+LIP+.4, 96, twist=1.2) for n, x, y, r, _ in BUTTONS if n not in ARROWS and n != "OK"]        # room for each button's lip under the curve
cuts += [plug(CROSS, 0, OK_Y, .35, 18, H+3), plug(CROSS, 0, OK_Y, 1.5, 18, CEIL)]
cuts += [box_bm(x-.6, x+.6, NAV_Y-2.2, NAV_Y+2.2, 20.5, CEIL-.001) for x in (-N/2, N/2)] + [box_bm(-3.2, 3.2, 119.2, 121, 20.5, CEIL-.001)]      # clears paper-thin slivers left between neighbouring pockets
cuts.append(vol_slot())
boolean(top, cuts, 'DIFFERENCE')

# ---------- parts ----------
def import_stl(path, name, material, layer, matrix):
    bpy.ops.wm.stl_import(filepath=path); o = bpy.context.selected_objects[0]; o.name = name
    o.data.transform(matrix); o.data.materials.clear(); o.data.materials.append(M[material]); LAYER[name] = layer
    return o
fm = Matrix.Translation((FX_LEFT+22.86, FY, FEATHER_Z)) @ Matrix.Rotation(math.pi/2, 4, 'Z')
fe = import_stl(ROOT + r"\cad\_source\maker-feather\feather-s3.stl", "Feather ESP32-S3", "feather", "parts", fm)
for m in ("steel", "chip", "black"): fe.data.materials.append(M[m])
for p in fe.data.polygons:                                                      # colour by where things sit on the board
    c = fm.inverted() @ p.center
    if c.z > 1.7:
        p.material_index = 1 if (c.x < 7 and 6 < c.y < 17) or (30.3 < c.x < 45 and 3.5 < c.y < 19.4) else \
                           3 if (c.x < 16 and c.y > 15) or (19 < c.x < 26 and 8 < c.y < 15) else 2
add("Motion sensor", box_bm(SX, SX+SENSOR[0], SY, SY+SENSOR[1], SZ, SZ+SENSOR[2]), "red", "parts")
boolean(bpy.data.objects["Motion sensor"], [cyl_bm(SX+d, SY+6.35, 0, 20, 1.65) for d in (2.54, 20.32)], 'DIFFERENCE')
add("Motion chip", box_bm(SX+9.93, SX+12.93, SY+4.85, SY+7.85, SZ+1.61, SZ+2.61), "chip", "parts")
add("Battery", rounded(-BAT[0]/2, BAT[0]/2, BY, BY+BAT[1], BZ, BZ+BAT[2], 2), "bat", "parts")
add("Battery lid", box_bm(-bw-1.1, bw+1.1, BY-1.8, BY+BAT[1]+1.0, LID_Z, LID_Z+1.2), "lid", "lid")
boolean(bpy.data.objects["Battery lid"], [box_bm(VX-2.9, VX-1.6-G, 77.2, 96.4, LID_Z+.6, 12.1), box_bm(VX+G, VX+1.3, 77.2, 96.4, LID_Z+.6, 12.1)], 'UNION')   # groove for the volume board
for n, (y0, y1, hw) in BOARDS.items():
    ch = 5.0 if n == "A" else 0                                                  # board A: two corners snipped to follow the round head
    b = add("Button board "+n, sh.prism([(-hw, y0), (hw, y0), (hw, y1-ch), (hw-ch, y1), (-hw+ch, y1), (-hw, y1-ch)] if ch else [(-hw, y0), (hw, y0), (hw, y1), (-hw, y1)], PCB_Z, PCB_Z+PCB_T), "perf", "boards")
zt = PCB_Z + PCB_T
boolean(bpy.data.objects["Button board A"], [box_bm(VX-3.8, 21, 77.0, 97.0, PCB_Z-1, PCB_Z+PCB_T+1)], 'DIFFERENCE')   # notch for the volume clickers
for n, x, y, r, brd in BUTTONS:
    add("Switch "+n, box_bm(x-3, x+3, y-3, y+3, zt+G, zt+SW_BODY), "black", "boards")
    add("Plunger "+n, cyl_bm(x, y, zt+SW_BODY+.01, zt+SW_TOTAL, 1.75), "brass", "boards")
    for i, (dx, dy) in enumerate(((-2.54, -3.81), (2.54, -3.81), (-2.54, 3.81), (2.54, 3.81))):   # legs through the holes, soldered
        add(f"Leg {n} {i}", cyl_bm(x+dx, y+dy, PCB_Z-1.9, PCB_Z-.01, .9, 12), "steel", "boards")
    rx = x - 1.2 if n == "Right" else x
    if n in ("Previous", "Next"): add("Resistor "+n, cyl_bm(x/2, y, zt+1.25-3.15, zt+1.25+3.15, 1.15, 16, 'Y'), "res", "boards")     # between the clickers, away from the antenna
    elif n == "Play": add("Resistor "+n, cyl_bm(-12, 92, zt+1.25-3.15, zt+1.25+3.15, 1.15, 16, 'X'), "res", "boards")               # on the big board, next to the volume ones
    else: add("Resistor "+n, cyl_bm(rx, y-5.6, zt+1.25-3.15, zt+1.25+3.15, 1.15, 16, 'X'), "res", "boards")
    if n in ARROWS: continue
    cap = add("Cap "+n, cyl_bm(x, y, zt+SW_TOTAL+.05, zt+SW_TOTAL+1.05, r+(.65 if n == "OK" else LIP), 96), "caps", "caps")
    boolean(cap, [sh.cap(sh.circle(r), x, y, zt+SW_TOTAL+.5, FACE[n], PE if n == "Power" else .9)], 'UNION')
# one cross-shaped cap over the four arrow clickers; the round OK button moves on its own through the middle
z0 = zt+SW_TOTAL+.05
pad = add("Cross pad", sh.ring_cap(CROSS, 0, OK_Y, z0, dish, 1.1, 1.1, 5.55, 6.6, 1.6), "caps", "caps")

add("Volume board", box_bm(VX-1.6, VX, 77.1, 96.5, LID_Z+1.3, 19.5), "perf", "side")
for n, y in VOL:
    add("Switch "+n, box_bm(VX+G, VX+SW_BODY, y-3, y+3, VZ-3, VZ+3), "black", "side")
    pl = cyl_bm(0, 0, 0, SW_TOTAL-SW_BODY-.01, 1.75); bmesh.ops.transform(pl, matrix=Matrix.Translation((VX+SW_BODY+.01, y, VZ)) @ Matrix.Rotation(math.pi/2, 4, 'Y'), verts=pl.verts)
    add("Plunger "+n, pl, "brass", "side")
    for i, (dy, dz) in enumerate(((-3.81, -2.54), (3.81, -2.54), (-3.81, 2.54), (3.81, 2.54))):
        lg = cyl_bm(0, 0, 0, 1.88, .9, 12); bmesh.ops.transform(lg, matrix=Matrix.Translation((VX-1.6-1.9, y+dy, VZ+dz)) @ Matrix.Rotation(math.pi/2, 4, 'Y'), verts=lg.verts)
        add(f"Leg {n} {i}", lg, "steel", "side")
    add("Resistor "+n, cyl_bm(-12, 80 if n == "VolDown" else 86, zt+1.25-3.15, zt+1.25+3.15, 1.15, 16, 'X'), "res", "boards")   # on the big button board
    cap = add("Cap "+n, side_bar(*((y-5.03, y+4.85) if n == "VolDown" else (y-4.85, y+5.03)), 3.6, VX+SW_TOTAL+.05, 40, .6), "caps", "vol"); boolean(cap, [sh.solid(0, T+.2)], 'INTERSECT')
    b = sh.cap(sh.rbox(4.4, 2.9, 2.6), y, VZ, VX+SW_TOTAL+.4, lambda a, c: sh.side_x(a, c)+1.1, .8)                # drawn as (along, up, out), then turned to face the side
    for v in b.verts: v.co = (v.co.z, v.co.x, v.co.y)
    bmesh.ops.recalc_face_normals(b, faces=b.faces); boolean(cap, [b], 'UNION')

# ---------- overlap check ----------
CHECK = [o for o in scene.objects if o.type == 'MESH']
trees = {}
for o in CHECK:
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    v = [x.co for x in bm.verts]
    trees[o.name] = (BVHTree.FromBMesh(bm), [min(c[i] for c in v) for i in range(3)], [max(c[i] for c in v) for i in range(3)], v[0].copy())
    bm.free()
def inside(p, tree):
    hits, d, q = 0, Vector((.3713, .5571, .7431)).normalized(), p.copy()
    for _ in range(400):
        h = tree.ray_cast(q, d)
        if h[0] is None: break
        hits += 1; q = h[0] + d*1e-4
    return hits % 2 == 1
def P3(v): return v.copy()
def FACES(name, idx):
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects[name].data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table(); return [P3(bm.faces[i].calc_center_median()) for i in idx]
def clash(a, b):
    ta, tb = trees[a], trees[b]
    if any(ta[1][i] > tb[2][i] or tb[1][i] > ta[2][i] for i in range(3)): return None
    n = len(ta[0].overlap(tb[0]))
    if n:
        q = [f for f in FACES(a, {i for i, _ in ta[0].overlap(tb[0])})]
        return f"{n} crossing faces, x {min(v.x for v in q):.1f}..{max(v.x for v in q):.1f} y {min(v.y for v in q):.1f}..{max(v.y for v in q):.1f} z {min(v.z for v in q):.1f}..{max(v.z for v in q):.1f}"
    if inside(ta[3], tb[0]) or inside(tb[3], ta[0]): return "one inside the other"
names = [o.name for o in CHECK]; bad = []; pairs = 0
for i, a in enumerate(names):
    for b in names[i+1:]:
        pairs += 1; c = clash(a, b)
        if c: bad.append((a, b, c))
# prove the check can fail: push the battery up into its lid and look again
bat = bpy.data.objects["Battery"]; bm = bmesh.new(); bm.from_mesh(bat.data); bmesh.ops.translate(bm, vec=(0, 0, 3), verts=bm.verts)
self_test = bool(BVHTree.FromBMesh(bm).overlap(trees["Battery lid"][0])); bm.free()
def zr(n): t = trees[n]; return round(t[1][2], 2), round(t[2][2], 2)
def near(a, b):   # smallest distance, sampled at the corners of a
    return round(min(trees[b][0].find_nearest(v.co)[3] for v in bpy.data.objects[a].data.vertices), 2)
_b = sh.solid(-1, 0); OUT = BVHTree.FromBMesh(_b); _b.free()
FE = trees["Feather ESP32-S3"]; TIP = [v.co for v in bpy.data.objects["Feather ESP32-S3"].data.vertices if v.co.y > FE[2][1]-6]     # last 6 mm of the board: the antenna end
gaps = {"nearest clicker leg to antenna end": round(min((bpy.data.objects[f"Leg {n} {i}"].data.vertices[0].co - q).length for n in ("Previous", "Play", "Next") for i in range(4) for q in TIP), 1),
        "battery to lid": near("Battery", "Battery lid"),
        "Feather top to button board": round(PCB_Z - zr("Feather ESP32-S3")[1], 2),
        "Feather top to solder legs": round(PCB_Z-1.9 - zr("Feather ESP32-S3")[1], 2),
        "battery lid to solder legs": round(PCB_Z-1.9 - (LID_Z+1.2), 2),
        "Feather board end (antenna) to battery": round(BY - trees["Feather ESP32-S3"][2][1], 2),
        "Feather to motion sensor": near("Motion sensor", "Feather ESP32-S3"),
        "volume board to Wi-Fi board": near("Volume board", "Feather ESP32-S3"), "volume board to cross pad": near("Volume board", "Cross pad"),
        "Feather left edge to wall (battery plug)": round(min(sh.side_x(y, 8) for y in (11, 14, 18)) - T + FX_LEFT, 2),
        "port face behind the outside": round(FACE_Y - .0, 2), "battery to case floor": near("Battery", "Case bottom"), "wall in front of the board corners": round(min(OUT.find_nearest(Vector((s*11.75, FY-.25, z)))[3] for s in (-1, 1) for z in (4.92, 6.6)), 2), "sensor to case": near("Motion sensor", "Case bottom")}
def thin(name, d):                                                               # thinnest wall, measured from the inside skin
    t = trees[name][0]; bm = sh.solid(1 if name == "Case top" else -1, 0); bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES_ONLY"); o = BVHTree.FromBMesh(bm); bm.free(); bm = sh.solid(1 if name == "Case top" else -1, d)
    r = [o.find_nearest(v.co)[3] for v in bm.verts]; self_cross = sum(1 for a, b in BVHTree.FromBMesh(bm).overlap(BVHTree.FromBMesh(bm)) if a < b and not ({v.index for v in bm.faces[a].verts} & {v.index for v in bm.faces[b].verts})) if not bm.faces.ensure_lookup_table() else 0
    bm.free(); return round(min(r), 2), round(max(r), 2), self_cross
report = {"case_mm": [round(v, 1) for v in (L, W, H-LOW)], "case_in": [round(v/25.4, 2) for v in (L, W, H-LOW)], "height_with_buttons_mm": round(max(t[2][2] for n, t in trees.items() if n.startswith(("Cap", "Cross")))-LOW, 2),
          "wall_min_max_and_self_crossings": {n: thin(n, T) for n in ("Case bottom", "Case top")},
          "parts": len(names), "pairs_checked": pairs, "overlaps": bad, "check_catches_a_deliberate_clash": self_test, "gaps_mm": gaps,
          "open_edges_and_volume_cm3": {o.name: open_edges(o.name) for o in CHECK if o.name.startswith(("Case", "Cap", "Cross", "Battery lid"))},
          "feather_z": zr("Feather ESP32-S3")}
json.dump(report, open(ROOT + rf"\print\fit-check-{VER}.json", "w"), indent=1)
print("FITCHECK", json.dumps(report))

# ---------- raised symbols: their own solids, set 0.5 mm into each button and standing 0.35 mm proud, so they print in a second colour ----------
SINK, RAISE = .5, .35
def flat(pts, z0=0, z1=1): return sh.prism(pts, z0, z1)
def line(pts, w=.95):                                                            # thick rounded line through the points
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a = math.atan2(y1-y0, x1-x0); out.append(flat([(x1+w/2*math.cos(a+q), y1+w/2*math.sin(a+q)) for q in [math.radians(d) for d in range(-90, 91, 15)]] + [(x0+w/2*math.cos(a+q), y0+w/2*math.sin(a+q)) for q in [math.radians(d) for d in range(90, 271, 15)]]))
    return out
def arc(cx, cy, rx, ry, a0, a1, n=20): return [(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)), cy+ry*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def sweep(pts, w=.95):                                                           # one clean outline along a smooth path, round ends
    a, b, n = [], [], len(pts); ang = []
    for i in range(n): p, q = pts[max(i-1, 0)], pts[min(i+1, n-1)]; ang.append(math.atan2(q[1]-p[1], q[0]-p[0]))
    for (x, y), g in zip(pts, ang): a.append((x-w/2*math.sin(g), y+w/2*math.cos(g))); b.append((x+w/2*math.sin(g), y-w/2*math.cos(g)))
    cap = lambda p, g, s: [(p[0]+w/2*math.cos(g+math.radians(d)), p[1]+w/2*math.sin(g+math.radians(d))) for d in range(s+15, s+180, 15)]
    return [flat(b + cap(pts[-1], ang[-1], -90) + a[::-1] + cap(pts[0], ang[0], 90))]
def hoop(cx, cy, rx, ry, w, n=48):                                               # oval ring, for the O
    bm = bmesh.new(); R = [[bm.verts.new((cx+(rx+g)*math.cos(2*math.pi*i/n), cy+(ry+g)*math.sin(2*math.pi*i/n), z)) for i in range(n)] for g, z in ((w/2, 0), (w/2, 1), (-w/2, 1), (-w/2, 0))]
    for a, b in zip(R, R[1:]+R[:1]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return [bm]
def turn(pts, deg): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return [(x*c-y*s, x*s+y*c) for x, y in pts]
def flip(pts): return [(-x, y) for x, y in pts][::-1]
CHEV = [(-.75, -1.6), (.8, 0), (-.75, 1.6)]; TRI = [(-1.1, -1.75), (1.75, 0), (-1.1, 1.75)]
SYMBOL = {n: line(turn(CHEV, a), 1.0) for n, a in ARROWS.items()}
SYMBOL.update({
    "Back": line([(-.95, 2.3), (-2.3, .95), (-.95, -.4)]) + sweep([(-2.25, .97), (-1, .97)] + arc(.9, -.5, 1.47, 1.47, 90, -90, 18) + [(-.9, -1.97)]),
    "Home": line([(-2.5, .1), (0, 2.3), (2.5, .1)]) + line([(-1.65, .5), (-1.65, -1.95), (1.65, -1.95), (1.65, .5)]),
    "Menu": line([(-2, 1.75), (2, 1.75)], .9) + line([(-2, 0), (2, 0)], .9) + line([(-2, -1.75), (2, -1.75)], .9),
    "Next": [flat([(x-.55, y) for x, y in TRI])] + line([(1.95, -1.5), (1.95, 1.5)]), "Previous": [flat([(x+.55, y) for x, y in flip(TRI)])] + line([(-1.95, -1.5), (-1.95, 1.5)]),
    "Play": [flat([(x-1.6, y) for x, y in TRI])] + line([(1.2, -1.45), (1.2, 1.45)], .9) + line([(2.75, -1.45), (2.75, 1.45)], .9),
    "OK": hoop(-1.55, 0, 1.05, 1.3, .8) + line([(.75, -1.3), (.75, 1.3)], .8) + line([(2.35, 1.3), (.95, 0), (2.4, -1.3)], .8),
    "VolUp": line([(-1.5, 0), (1.5, 0)]) + line([(0, -1.5), (0, 1.5)]), "VolDown": line([(-1.5, 0), (1.5, 0)])})
def power_face(x, y): r = math.hypot(x, y-PY); q = max(0, r-(PR-PE)); return dome(x, y) - (PE - math.sqrt(max(0, PE*PE-q*q)))      # the dome with its rounded rim
def set_in(name, cap, solids, layer, place, clip=None):
    o = add(name, solids[0], "ink", layer); boolean(o, solids[1:], 'UNION')
    if clip: boolean(o, [clip], 'INTERSECT')
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .7 and abs(e.verts[0].co.z-e.verts[1].co.z) < .5], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    for v in bm.verts: v.co = place(v.co.x, v.co.y, RAISE if v.co.z > .5 else -SINK)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); boolean(cap, [bm], 'DIFFERENCE')
for n, x, y, r, _ in BUTTONS:
    k = 1.22 if n in ARROWS else 1; cx, cy = x*k, OK_Y+(y-OK_Y)*k if k > 1 else y; c = bpy.data.objects["Cross pad" if n in ARROWS else "Cap "+n]
    if n == "Power": set_in("Icon mark", c, sweep(arc(0, -.35, 2.7, 2.7, 130, 410, 40), 1.1) + line([(0, .5), (0, 3.2)], 1.1), "caps", lambda a, b, h: (a, b+PY, power_face(a, b+PY)+h))     # plain power sign
    else: set_in("Icon "+n, c, SYMBOL[n], "caps", lambda a, b, h, f=FACE[n], cx=cx, cy=cy: (a+cx, b+cy, f(a+cx, b+cy)+h))
for n, y in VOL: set_in("Vicon "+n, bpy.data.objects["Cap "+n], SYMBOL[n], "vol", lambda a, b, h, y=y: (sh.side_x(a+y, b+VZ)+1.1+h, a+y, b+VZ))
sealed = {o.name: open_edges(o.name) for o in scene.objects if o.name.startswith(("Cap ", "Cross", "Icon", "Vicon"))}
report["after_symbols_open_edges_and_volume_cm3"] = sealed; report["symbols_not_sealed"] = [n for n, q in sealed.items() if q[0]]
json.dump(report, open(ROOT + rf"\print\fit-check-{VER}.json", "w"), indent=1); print("FITCHECK2", report["symbols_not_sealed"] or "all buttons and symbols sealed", "top of Power button", round(max(v.co.z for v in bpy.data.objects["Icon mark"].data.vertices)-LOW, 2))

# ---------- STL for printing ----------
for n, f in (("Case bottom", "case-bottom"), ("Case top", "case-top"), ("Battery lid", "battery-lid")):
    bpy.ops.object.select_all(action='DESELECT'); bpy.data.objects[n].select_set(True)
    bpy.ops.wm.stl_export(filepath=ROOT + rf"\print\{f}-{VER}.stl", export_selected_objects=True, global_scale=1.0)
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.name.startswith("Cap ") or o.name == "Cross pad": o.select_set(True)
bpy.ops.wm.stl_export(filepath=ROOT + rf"\print\button-caps-{VER}.stl", export_selected_objects=True, global_scale=1.0)
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
    if o.name.startswith(("Icon", "Vicon")): o.select_set(True)
bpy.ops.wm.stl_export(filepath=ROOT + rf"\print\button-symbols-green-{VER}.stl", export_selected_objects=True, global_scale=1.0)

bpy.ops.wm.save_as_mainfile(filepath=ROOT + rf"\cad\models\handheld-remote-{VER}.blend")
if not RENDER: sys.exit(0)

# ---------- pictures ----------
for o in scene.objects:                                                          # smooth shading on curves, crisp on corners
    if o.type == 'MESH' and (o.name.startswith(("Case", "Cap", "Cross", "Plunger", "Icon", "Vicon"))): o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28))
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .82, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
for loc, e, s in (((-160, -80, 330), 1.3e6, 190), ((220, 160, 260), 9e5, 160)):
    li = bpy.data.lights.new("l", 'AREA'); li.energy = e; li.size = s
    o = bpy.data.objects.new("l", li); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 70, 40)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = 'ORTHO'; cam.data.clip_end = 5000
s = scene; s.render.engine = 'CYCLES'; s.cycles.samples = 96; s.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s.cycles.device = 'GPU'
except Exception as e: print("CPU render:", e)
s.view_settings.view_transform = 'Standard'
def shot(name, lift, hide, target, direction, scale, res, pts):
    for o in s.objects:
        if o.name in LAYER:
            o.location.z = lift.get(LAYER[o.name], 0)
            if LAYER[o.name] == 'vol': o.location.x = 22 if lift else 0
            o.hide_render = LAYER[o.name] in hide
    cam.location = Vector(target) + Vector(direction).normalized()*900
    cam.rotation_euler = (0, 0, 0) if direction[2] == 1 else (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale; s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = ROOT + rf"\pictures\_raw-{name}-{VER}.png"; bpy.context.view_layer.update()
    out = {}
    for k, (x, y, z, layer) in pts.items():
        c = world_to_camera_view(s, cam, Vector((x, y, z + lift.get(layer, 0)))); out[k] = [c.x*res[0], (1-c.y)*res[1]]
    json.dump(out, open(ROOT + rf"\pictures\_raw-{name}-{VER}.json", "w"))
    bpy.ops.render.render(write_still=True)
LIFT = {"bottom": 0, "side": 100, "vol": 100, "parts": 42, "lid": 72, "boards": 100, "caps": 130, "top": 182}
shot("exploded", LIFT, set(), (0, 76, 103), (1.0, -1.15, .95), 312, (1440, 1800), {
    "top": (23, 60, 18, "top"), "caps": (17, NAV_Y, 25, "caps"), "power": (5, OK_Y+10*P, 26.6, "caps"), "boards": (17, 54, 15.4, "boards"), "lid": (18, 100, 10, "lid"),
    "battery": (17, 97, 6, "parts"), "sensor": (11, 140, 11, "parts"), "vol": (47.4, 92, 15.7, "vol"), "chip": (-3, 42, 8, "parts"), "bottom": (23, 60, 8, "bottom")})
shot("inside", {}, {"top", "caps", "lid", "boards"}, (0, L/2, 10), (0, -.0001, 1), 174, (1000, 2000), {
    "bat0": (-17, BY, 8, "x"), "bat1": (17, 100, 8, "x"), "ant": (0, 54, 8, "x"), "sens": (11.4, 139.5, 8, "x"), "vol": (26, 86.8, 8, "x"), "usb": (usb_x, 3, 8, "x"), "chip": (11.4, 30, 8, "x"),
    "c0": (-W/2, 0, 0, "x"), "c1": (W/2, L, 0, "x")})
shot("outside", {}, set(), (0, L/2, 12), (.55, -1.0, 1.9), 168, (1200, 1500), {})
shot("buttons", {}, set(), (0, 104, 24), (.35, -1.0, 1.5), 72, (1300, 1300), {})
shot("side", {}, set(), (0, L/2, 12), (1, 0, .12), 168, (1500, 520), {})
shot("back", {}, set(), (0, L/2, 12), (-.5, -1.0, -1.7), 168, (1200, 1500), {})
shot("port", {}, set(), (0, 4, 10), (.25, -1.0, .22), 62, (1200, 760), {})
