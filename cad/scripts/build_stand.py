# Charging stand for the handheld remote (v05). Run after build_remote.py. The cup is cut with the remote's own curve.
# blender -b --factory-startup --python build_stand.py -- [--no-render]     mm; X = width, Y = back, Z = up from the table.
import os as _os; HERE = _os.path.dirname(_os.path.abspath(__file__)); REPO = _os.path.dirname(_os.path.dirname(HERE))
import bpy, bmesh, json, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, HERE); import remote_shape as sh
R = REPO; VER = "v2"; SV = "v3"   # SV: stand version. v3: foot 126 mm wide (was 100), so the volume buttons cannot tip it as easily
bpy.ops.wm.open_mainfile(filepath=R + rf"\cad\models\handheld-remote-{VER}.blend"); S = bpy.context.scene; REMOTE = list(S.objects)
LEAN, Z0, ZC, RIM = 35.0, 46.0, 13.0, 17.0        # lean back (degrees), tail height, middle of the tail, cup depth
PORT_Z, PLATE_Y = 8.2, 3.87                         # port middle, and the flat inside the charging hole (remote script)
PLUG, PLUG_LEN = (11.6, 6.2), 22.0                  # the cable's plastic plug body: GUESS, measure your cable
D = Matrix.Translation((0, 0, Z0)) @ Matrix.Rotation(math.radians(90-LEAN), 4, 'X') @ Matrix.Translation((0, 0, -ZC))     # remote -> standing in the stand
M = {m.name: m for m in bpy.data.materials}; NEW = {}
def add(name, bm, mat, m=None):
    if m: bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(M[mat]); NEW[name] = o; return o
def boolean(o, tools, op):
    for bm in tools:
        me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); t = bpy.data.objects.new("t", me); S.collection.objects.link(t)
        m = o.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = t
        new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); old = o.data; o.data = new; bpy.data.meshes.remove(old); bpy.data.objects.remove(t)
def T(bm, m=D): bmesh.ops.transform(bm, matrix=m, verts=bm.verts); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)) @ Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)), verts=bm.verts); return bm
def cyl(p, q, r, seg=32):
    p, q = Vector(p), Vector(q); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=(q-p).length)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p+q)/2) @ (q-p).to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=bm.verts); return bm
def loft(rows, closed=False):
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rows]; n = len(rows[0])
    for a, b in zip(V, V[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bm.faces.new(V[0]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
N = 144
def section(y, d):                                   # the remote's outline at length y, grown by d: (x, z) around the middle
    w, t, b = sh.dims(y)
    def f(x, z): z = z+ZC-sh.SPLIT; h, n = (t, sh.NT) if z > 0 else (b, sh.NB); return abs(x/w)**n + abs(z/h)**n - 1
    p = sh.ring(f, 0, N); out = []
    for i in range(N):
        a, b2 = p[i-1], p[(i+1) % N]; tx, tz = b2[0]-a[0], b2[1]-a[1]; k = math.hypot(tx, tz); out.append((p[i][0]+tz/k*d, p[i][1]-tx/k*d))
    return out
def at(y, d): return [D @ Vector((x, y, z+ZC)) for x, z in section(y, d)]
AX, BY_, CY = 63.0, 69.0, 24.0                        # foot: half width, half depth, how far back its middle sits
def foot(g, z, a=AX, b=BY_, cy=CY, n=2.2): return [Vector((x, cy-q, z)) for x, q in sh.ring(lambda x, q: abs(x/(a+g))**n + abs(q/(b+g))**n - 1, 0, N, 150)]
u = (D.to_3x3() @ Vector((0, 1, 0))).normalized()
top = at(RIM, 3.6); base = foot(0, 3); rows = [foot(-3*(1-math.sin(a)), 3-3*math.cos(a)) for a in [i*math.pi/12 for i in range(6)]]
mid = sum(top, Vector())/N
for k in range(33):
    s = k/32; row = []
    for p0, p3 in zip(base, top):
        out = p3-mid; p1 = p0 + Vector((-p0.x*.05, -(p0.y-CY)*.10, 15)); p2 = p3 + out*.22 - u*13
        row.append(p0*(1-s)**3 + p1*3*s*(1-s)**2 + p2*3*s*s*(1-s) + p3*s**3)
    rows.append(row)
rows += [at(RIM+1.5*math.sin(a), 3.6-1.5*(1-math.cos(a))) for a in [i*math.pi/12 for i in range(1, 7)]]
body = add("Stand", loft(rows), "case")
cup = sh.solid(0, -.4); bmesh.ops.translate(cup, vec=(0, .35, 0), verts=cup.verts)                       # rests on the tail tip, 0.4 mm of room around the sides
lead = loft([at(RIM+k, .4+g) for k, g in ((-.4, 0), (.4, .25), (1.0, .7), (1.5, 1.4), (4, 1.4))])          # soft lead-in at the rim
hole = sh.prism([(x, z+PORT_Z) for x, z in sh.ring(sh.rbox(6.75, 3.85, 3.8), 0, 96)], -12, 12)               # plug comes up through here (drawn flat, turned along the remote)
flip = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
WX, WZ0, WZ1, WY0, WY1 = 11.8, PORT_Z-8.3, PORT_Z+8.3, -19.0, -3.6                                        # well for the plug clamp
cuts = [T(cup), lead, T(hole, D @ flip), T(box(-WX, WX, WY0-1, WY1, WZ0, WZ1)), T(box(-22.5, 22.5, -52, WY0, PORT_Z-9.5, PORT_Z+9.5))]
cuts += [loft([foot(0, z, a, b, cy) for z, a, b, cy in ((-1, 36, 36, -2), (4, 36, 36, -2), (22, 14, 12, -13))])]     # hollow for the cable, sloped so it prints without support
cuts += [T(cyl((s*17.5, WY0-1, PORT_Z), (s*17.5, WY0+11, PORT_Z), 1.25)) for s in (-1, 1)]                      # screw holes for the bar
cuts += [box(-3.2, 3.2, 10, 110, -1, 3.6), cyl((0, 10, 3.6), (0, 110, 3.6), 3.2)]                                # cable leaves at the back
COINS = [(-17.8, 45), (17.8, 45)]; cuts += [cyl((x, y, -1), (x, y, 18.4), 12.7, 64) for x, y in COINS]            # weight: a stack of 10 US quarters (24.3 mm, 5.67 g each) goes in each, under a stick-on foot
boolean(body, cuts, 'DIFFERENCE')
# plug clamp: two halves squeezed around the cable's plug by two small screws, then slid up into the well
for nme, a, b in (("Plug clamp front", PORT_Z+.4, WZ1-.25), ("Plug clamp back", WZ0+.25, PORT_Z-.4)):
    o = add(nme, box(-WX+.25, WX-.25, WY0+.1, WY1-.2, a, b), "caps", D)
    boolean(o, [T(sh.prism([(x, z+PORT_Z) for x, z in sh.ring(sh.rbox(PLUG[0]/2+.05, PLUG[1]/2+.05, 2.9), 0, 96)], -40, 12), D @ flip)] + [T(cyl((s*8.9, -11, -9), (s*8.9, -11, 30), 1.15 if "back" in nme else 1.5)) for s in (-1, 1)], 'DIFFERENCE')
bar = add("Stand bar", box(-21.5, 21.5, WY0-3.1, WY0-.1, PORT_Z-6.5, PORT_Z+6.5), "caps", D)
boolean(bar, [T(cyl((0, -30, PORT_Z), (0, 0, PORT_Z), 3.6)), T(box(-2.6, 2.6, -30, 0, PORT_Z, PORT_Z+12))] + [T(cyl((s*17.5, -30, PORT_Z), (s*17.5, 0, PORT_Z), 1.6)) for s in (-1, 1)], 'DIFFERENCE')
# stand-in for a normal straight USB-C cable
F = PLATE_Y - .17
add("Cable plug", sh.prism([(x, z+PORT_Z) for x, z in sh.ring(sh.rbox(PLUG[0]/2, PLUG[1]/2, 2.8), 0, 96)], F-PLUG_LEN, F), "battery", D @ flip)
add("Cable tip", sh.prism([(x, z+PORT_Z) for x, z in sh.ring(sh.rbox(4.12, 1.2, 1.19), 0, 64)], F+.02, F+6.65), "steel", D @ flip)
p0 = D @ Vector((0, F-PLUG_LEN-.02, PORT_Z)); ctrl = [p0, p0-u*17, Vector((0, -26, 1.6)), Vector((0, 26, 3.0))]; nn = Vector((0, math.cos(math.radians(LEAN)), -math.sin(math.radians(LEAN)))); p1 = p0-u*6; RB = (p1.z-2.7)/(1+math.sin(math.radians(LEAN)))      # 6 mm straight, then one even bend toward the back
path = [p0] + [p1+nn*RB-nn*RB*math.cos(a)-u*RB*math.sin(a) for a in [math.radians((90+LEAN)*i/24) for i in range(25)]] + [Vector((0, y, 2.7)) for y in (20, 44, 64, 100, 140)]
rr = []
for i, p in enumerate(path):
    t = (path[min(i+1, len(path)-1)]-path[max(i-1, 0)]).normalized(); a = Vector((1, 0, 0)); b = t.cross(a); rr.append([p+(a*math.cos(k*math.pi/12)+b*math.sin(k*math.pi/12))*1.9 for k in range(24)])
add("Cable", loft(rr), "battery")
bend = min(1/max(1e-9, 4*abs((b-a).cross(c-b).length/2)/((b-a).length*(c-b).length*(c-a).length)) for a, b, c in zip(path[1:26], path[2:26], path[3:26]))

for o in REMOTE: o.matrix_world = D @ o.matrix_world
bpy.context.view_layer.update()
def tree(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces); t = BVHTree.FromBMesh(bm); v = [x.co.copy() for x in bm.verts]; bm.free(); return t, v
def solid_info(o):
    n = bmesh.new(); n.from_mesh(o.data); bmesh.ops.remove_doubles(n, verts=n.verts, dist=1e-4); k = sum(not e.is_manifold for e in n.edges); v = n.calc_volume()/1000; seen = set(); parts = 0
    for f in n.faces:
        if f in seen: continue
        parts += 1; st = [f]; seen.add(f)
        while st:
            for e in st.pop().edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
    c = Vector(); tot = 0; bmesh.ops.triangulate(n, faces=n.faces)
    for f in n.faces: a, b, d = (v_.co for v_ in f.verts); q = a.dot(b.cross(d)); tot += q; c += (a+b+d)/4*q
    n.free(); return k, round(v, 1), parts, c/tot
C = {n: tree(o) for n, o in NEW.items()}; C.update({n: tree(bpy.data.objects[n]) for n in ("Case bottom", "Case top", "Feather ESP32-S3")}); names = list(C); bad = []
for i, a in enumerate(names):
    for b in names[i+1:]:
        k = C[a][0].overlap(C[b][0])
        if k: bad.append((a, b, len(k)))
def gap(a, b): return round(min(min(C[b][0].find_nearest(v)[3] for v in C[a][1]), min(C[a][0].find_nearest(v)[3] for v in C[b][1])), 2)
_b = bmesh.new(); _b.from_mesh(body.data); bmesh.ops.triangulate(_b, faces=_b.faces); TRI = [[v.index for v in f.verts] for f in _b.faces]; _b.free()
info = {n: solid_info(o)[:3] for n, o in NEW.items()}; vs, cs = solid_info(body)[1], solid_info(body)[3]
AR = sum(((b-a).cross(c-a)).length/2 for a, b, c in ((C["Stand"][1][i] for i in t) for t in TRI))/100; m1, m2 = ((vs-AR*.12)*.15+AR*.12)*1.24, 105.0; cr = D @ Vector((0, 75, 13)); cn = Vector((0, 45, 9)); mc = 113.4; cg0 = (cs*m1 + cr*m2)/(m1+m2); cg = (cs*m1 + cr*m2 + cn*mc)/(m1+m2+mc)                 # half-filled print, remote about 105 g: guesses
OKY = 71.5+12*2.54; TIP = {}; NOCOIN = {}
for k, y, z in (("Power", OKY+25.4, 28.2), ("Up", OKY+10.16, 27.4), ("OK", OKY, 27), ("Home", 71.5, 27.5), ("Play", 57.5, 27.3)):          # push straight into a button until the back edge of the foot is the pivot
    q, f = D @ Vector((0, y, z)), D.to_3x3() @ Vector((0, 0, -1)); rear = max(v.y for v in C["Stand"][1] if v.z < .02); arm = f.y*q.z + f.z*(rear-q.y); TIP[k], NOCOIN[k] = [round(m/1000*9.81*(rear-g.y)/arm, 2) if arm > 0 else 99 for m, g in ((m1+m2+mc, cg), (m1+m2, cg0))]
q = D @ Vector((27, 91.88, 15.7)); TIP["Volume, sideways"] = round((m1+m2+mc)/1000*9.81*max(v.x for v in C["Stand"][1] if v.z < .02)/q.z, 2)
ys = [v.y for v in C["Stand"][1]]; zs = [v.z for v in C["Stand"][1]]; xs = [v.x for v in C["Stand"][1]]
# lifting it straight out: slide the remote up in steps and look for contact
slide = []
for k in range(1, 25):
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects["Case bottom"].data); bm.transform(Matrix.Translation(u*k) @ D); bmesh.ops.triangulate(bm, faces=bm.faces); t = BVHTree.FromBMesh(bm); bm.free(); slide.append(len(t.overlap(C["Stand"][0])))
rep = {"stand_mm": [round(max(q)-min(q), 1) for q in (xs, ys, zs)], "docked_height_mm": round(max(v.z for v in C["Case top"][1]), 1), "open_edges_volume_pieces": info, "overlaps": bad,
       "remote to stand": gap("Case bottom", "Stand"), "plug to hole edge": gap("Cable plug", "Case bottom"), "cable to stand": gap("Cable", "Stand"), "cable bend radius": round(bend, 1), "tip inside port mm": round(F+6.65-4.22, 2),
       "contact while lifting out": slide, "tips over at N (needs 1.27 or more)": TIP, "same without the coins": NOCOIN, "guessed weights g": {"stand print": round(m1), "remote": m2, "coins": mc}, "balance point y": round(cg.y, 1), "foot from/to y": [round(min(ys), 1), round(max(ys), 1)]}
print("STAND", json.dumps(rep)); json.dump(rep, open(R + rf"\print\stand-check-{SV}.json", "w"), indent=1)
for n, f, back in (("Stand", "stand", False), ("Plug clamp front", "stand-plug-clamp-front", True), ("Plug clamp back", "stand-plug-clamp-back", True), ("Stand bar", "stand-bar", True)):
    o = NEW[n].copy(); o.data = NEW[n].data.copy(); S.collection.objects.link(o)
    if back: o.data.transform(Matrix.Rotation(math.pi/2, 4, 'X') @ D.inverted())                                      # laid flat for printing
    lo = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, -lo)))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.wm.stl_export(filepath=R + rf"\print\{f}-{SV if n == 'Stand' else VER}.stl", export_selected_objects=True); bpy.data.objects.remove(o)
for o in S.objects:
    if o.type == 'MESH' and not o.name.startswith("table"): o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28))
bpy.ops.wm.save_as_mainfile(filepath=R + rf"\cad\models\handheld-remote-stand-{SV}.blend")
if "--no-render" in sys.argv: sys.exit(0)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .82, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
for loc, e, s in (((-220, -260, 330), 1.8e6, 190), ((260, 40, 300), 1.1e6, 160)):
    li = bpy.data.lights.new("l", 'AREA'); li.energy = e; li.size = s; o = bpy.data.objects.new("l", li); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 10, 90))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
t = bpy.data.materials.new("table"); t.use_nodes = True; t.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.52, .53, .55, 1); t.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
me = bpy.data.meshes.new("table"); me.from_pydata([(-3000, -3000, -.02), (3000, -3000, -.02), (3000, 3000, -.02), (-3000, 3000, -.02)], [], [(0, 1, 2, 3)]); me.materials.append(t); S.collection.objects.link(bpy.data.objects.new("table", me))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 5000
S.render.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.use_denoising = True; S.view_settings.view_transform = 'Standard'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as e: print("CPU render:", e)
def shot(name, target, direction, scale, res):
    cam.location = Vector(target)+Vector(direction).normalized()*900; cam.rotation_euler = (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = scale; S.render.resolution_x, S.render.resolution_y = res
    S.render.filepath = R + rf"\pictures\_raw-{name}-{SV}.png"; bpy.ops.render.render(write_still=True)
shot("docked", (0, 14, 92), (.62, -1, .42), 228, (1200, 1500))
for o in REMOTE: o.hide_render = True
shot("stand", (0, 10, 32), (.5, -1, .85), 172, (1200, 1000))
for o in REMOTE: o.hide_render = False
cm = bpy.data.materials.new("cut face"); cm.use_nodes = True; cm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.62, .45, .20, 1)
bm = box(.01, 200, -200, 300, -50, 400); me = bpy.data.meshes.new("knife"); bm.to_mesh(me); bm.free(); me.materials.append(cm); knife = bpy.data.objects.new("knife", me); S.collection.objects.link(knife); knife.hide_render = True
for o in list(S.objects):
    if o.name.startswith(("Case", "Stand", "Plug clamp", "Battery lid")):
        m = o.modifiers.new("cut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'; m.object = knife
    elif o.name.startswith(("Volume board", "Vicon", "Cap Vol")) or (o.name.startswith(("Switch", "Plunger", "Leg")) and "Vol" in o.name): o.hide_render = True
shot("cutaway", (0, 14, 62), (1, -.25, .12), 172, (1300, 1300))
