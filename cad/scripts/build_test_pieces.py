# Small test prints cut from the real remote, plus a weighted dummy for testing the stand. Run after build_remote.py and build_stand.py.
# blender -b --factory-startup --python build_test_pieces.py -- [--no-render] [--models FOLDER --ver v2 --stand-ver v3 --out FOLDER]
# mm; X = width, Y = length (0 = tail), Z = up (front of the remote).
import os, sys, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
import remote_shape as sh
A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
def arg(k, d): return A[A.index(k)+1] if k in A else d
VER = arg("--ver", "v2"); SV = arg("--stand-ver", "v3"); MODELS = arg("--models", os.path.join(REPO, "cad", "models")); OUT = arg("--out", os.path.join(REPO, "test-pieces")); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(MODELS, f"handheld-remote-{VER}.blend")); S = bpy.context.scene; SRC = {o.name: o for o in S.objects if o.type == 'MESH'}
MARK = [n for n in ("Icon mark", "Icon Power") if n in SRC][0]
def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)) @ Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)), verts=bm.verts); return bm
def cyl(x, y, z0, z1, r, seg=64):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1-z0); bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, (z0+z1)/2)) @ Matrix.Rotation(.02, 4, 'Z'), verts=bm.verts); return bm
def obj(name, bm): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def copy(src, name): o = SRC[src].copy(); o.data = SRC[src].data.copy(); o.name = name; S.collection.objects.link(o); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); return o
def boolean(o, tools, op):
    for bm in tools:
        t = obj("t", bm); m = o.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.solver = 'EXACT'; m.object = t
        new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = new; bpy.data.objects.remove(t)
    return o
def cut(src, name, y0, y1): return boolean(copy(src, name), [box(-60, 60, y0, y1, -30, 60)], 'INTERSECT')
P = {}                                                      # name -> (object, turn for printing)
END = Matrix.Rotation(-math.pi/2, 4, 'X')                   # stands on the end that points to the head, the way the case is meant to print
FLAT, OVER = Matrix(), Matrix.Rotation(math.pi, 4, 'X')
# 0: dummy remote, two halves, hollow for quarters, with places for a real clicker at the volume-up and power buttons
OKY = 71.5+12*2.54; VUP = 86.8+2*2.54; PWR = OKY+25.4; VZ = 15.7; VXO = sh.side_x(VUP, VZ); PZ = sh.top_z(0, PWR)
sock = lambda: [box(VXO-3.2, 40, VUP-4.4, VUP+4.4, VZ-3.3, VZ+3.3)]
dock = lambda: [sh.prism([(x, z) for x, z in sh.ring(sh.rbox(a, b, b-.001), 0, 96)], z0, z1) for a, b, z0, z1 in ((6.75, 3.7, -3.87, 3), (4.8, 1.95, -12.5, -3.5))]
STAND_UP = Matrix.Translation((0, 0, 8.2)) @ Matrix.Rotation(math.pi/2, 4, 'X')
CY, CR, CZ0, CZ1 = 75, 12.7, 2.5, 21.0                      # coin pocket: 24.3 mm quarters, 1.75 mm each
for side, n, m in ((-1, "0-dummy-remote-back", OVER), (1, "0-dummy-remote-front", FLAT)):
    o = obj(n, sh.solid(side)); t = [cyl(0, CY, CZ0, CZ1, CR)] + sock() + [cyl(x, y, 10, 21, .95, 24) for x, y in ((14, 40), (-14, 118))]
    if side == 1: t.append(box(-4.4, 4.4, PWR-3.3, PWR+3.3, PZ-3.2, 40))
    else:
        for b in dock(): bmesh.ops.transform(b, matrix=STAND_UP, verts=b.verts); t.append(b)
    P[n] = (boolean(o, t, 'DIFFERENCE'), m)
# 1: screw posts, same size as in the case (7 mm across, 6.2 mm deep hole), four hole sizes, 1 to 4 dots
HOLES = (3.3, 3.5, 3.6, 3.8); o = obj("1-screw-posts", box(-28, 28, -7, 7, 0, 2.4))
boolean(o, [cyl(-21+14*i, 1, 2, 11, 3.5) for i in range(4)] + [cyl(-21+14*i+(j-i/2)*2.4, -5, 2, 3.0, .8, 24) for i in range(4) for j in range(i+1)], 'UNION')
boolean(o, [cyl(-21+14*i, 1, 4.8, 12, d/2) for i, d in enumerate(HOLES)], 'DIFFERENCE'); P["1-screw-posts"] = (o, Matrix.Rotation(math.pi/2, 4, 'X'))
# 2: the Back / Home / Menu row, both halves; the three caps are made slightly different so the gaps are 0.25, 0.35, 0.45
for s, n in (("Case bottom", "back"), ("Case top", "front")): P[f"2-button-row-case-{n}"] = (cut(s, f"2-button-row-case-{n}", 64.45, 78.4), END)
for b, x, g in (("Back", -12.7, .25), ("Home", 0, .35), ("Menu", 12.7, .45)):
    o = copy("Cap "+b, f"2-button-{b.lower()}-gap-{g}"); k = (5.35-g)/5; o.data.transform(Matrix.Translation((x, 71.5, 0)) @ Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-x, -71.5, 0))); P[o.name] = (o, FLAT)
# 3: tail end, long enough to hold the whole Wi-Fi board   4: battery slice   5: volume buttons   6: seam   8: power button
for num, what, y0, y1 in ((3, "tail-end", -5, 64.4), (5, "volume", 74, 100.5), (6, "seam", 41.9, 51.2)):
    for s, n in (("Case bottom", "back"), ("Case top", "front")): P[f"{num}-{what}-{n}"] = (cut(s, f"{num}-{what}-{n}", y0, y1), END)
P["4-battery-case-back"] = (cut("Case bottom", "4-battery-case-back", 64.45, 85), END); P["4-battery-cover"] = (cut("Battery lid", "4-battery-cover", 64.45, 85), FLAT); P["5-volume-battery-cover"] = (cut("Battery lid", "5-volume-battery-cover", 74, 100.5), FLAT)
for b, n in (("VolDown", "down"), ("VolUp", "up")): P[f"5-volume-button-{n}"] = (copy("Cap "+b, f"5-volume-button-{n}"), Matrix.Rotation(-math.pi/2, 4, 'Y'))      # flat back on the bed
P["8-power-button"] = (copy("Cap Power", "8-power-button"), FLAT); P["8-power-button-sign"] = (copy(MARK, "8-power-button-sign"), FLAT)

# 9: cord clips for the stand's back groove (6.4 mm wide, round roof at 6.8 mm). The clip pushes the cord against the roof; its wide end sits in the hollow, so a tug can't pull it out
ROOF, GW, MOUTH, PINCH = 6.8, 3.2, 34.0, .4; CORDS = (3.0, 3.5, 4.0, 4.5); CLIP = {}
def rod(x, z, y0, y1, r, seg=64): b = cyl(0, 0, -(y1-y0)/2, (y1-y0)/2, r, seg); bmesh.ops.transform(b, matrix=Matrix.Translation((x, (y0+y1)/2, z)) @ Matrix.Rotation(math.pi/2, 4, 'X'), verts=b.verts); return b
def clip(d, ribs=True):
    low = ROOF-d+PINCH; o = obj("clip", box(-GW+.15, GW-.15, 29.2, MOUTH+20, .3, ROOF-GW))                        # low: where the cord rests
    boolean(o, [rod(0, ROOF-GW, 29.2, MOUTH+20, GW-.15)], 'UNION'); boolean(o, [box(-20, 20, 0, 90, .3, low+.9)], 'INTERSECT')
    boolean(o, [box(-7.5, 7.5, 29.2, MOUTH-.9, .3, 3.3)], 'UNION')
    cuts = [rod(0, low+d/2, 20, 70, d/2), box(-1.5, 1.5, MOUTH+18, MOUTH+21, 0, 1.4)]                               # bed for the cord, and a notch to pry it out
    boolean(o, cuts + [cyl(x, y, -1, 9, .7, 24) for x, y in ((-5.4, 30.3), (5.4, 30.3), (-5.4, 32.0), (5.4, 32.0))[:CORDS.index(d)+1]], 'DIFFERENCE')
    if ribs:
        for y in (39, 44, 49):                                                                                   # small ridges that bite the cord
            b = box(-d/2-.2, d/2+.2, y-.3, y+.3, low-.5, low+.35); boolean(o, [b], 'UNION')
        boolean(o, [rod(s*(GW-.25), 1.9, y0, y0+3, .35, 16) for s in (-1, 1) for y0 in (36.05, 48.05)], 'UNION')           # crush ribs: 0.1 mm wider than the groove on each side
    return o
for d in CORDS: CLIP[d] = clip(d)
bm = bmesh.new()
for i, d in enumerate(CORDS): me = CLIP[d].data.copy(); me.transform(Matrix.Translation((-28.5+19*i, 0, 0))); bm.from_mesh(me)
P["9-cord-clips"] = (obj("9-cord-clips", bm), FLAT)

def info(o):                                                # open edges, volume, area, separate lumps, thinnest lump
    n = bmesh.new(); n.from_mesh(o.data); bmesh.ops.remove_doubles(n, verts=n.verts, dist=1e-4); bad = sum(not e.is_manifold for e in n.edges); v = n.calc_volume()/1000; a = sum(f.calc_area() for f in n.faces)/100
    seen = set(); lumps = []
    for f in n.faces:
        if f in seen: continue
        st, k = [f], []; seen.add(f)
        while st:
            q = st.pop(); k.append(q)
            for e in q.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        vs = [w.co for q in k for w in q.verts]; lumps.append([round(max(c[i] for c in vs)-min(c[i] for c in vs), 1) for i in range(3)])
    n.free(); return bad, v, a, lumps
def grams(v, a): return ((v-min(v, a*.12))*.15 + min(v, a*.12))*1.24        # 1.2 mm walls, 15% fill, PLA: an estimate
def tree(o, m=Matrix()):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(m @ o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces); t = BVHTree.FromBMesh(bm); bm.free(); return t
rep = {"pieces": {}}
for n, (o, m) in P.items():
    b, v, a, l = info(o); rep["pieces"][n] = {"open_edges": b, "cm3": round(v, 2), "grams_estimate": round(grams(v, a), 1), "separate_lumps": len(l), "lump_sizes": l if len(l) > 1 else None}
# do the pieces of each test go together without touching?
names = list(P); hits = []
PARTS = [n for n in SRC if n.startswith(("Feather", "Battery", "Volume board", "Switch", "Plunger", "Button board"))]
TR = {n: tree(P[n][0]) for n in names}; TS = {n: tree(SRC[n]) for n in PARTS}
for i, a in enumerate(names):
    for b in names[i+1:]:
        if a[0] == b[0] and a[0] != "8" and TR[a].overlap(TR[b]): hits.append((a, b))
    if a[0] not in "01489":
        for p in PARTS:
            if TR[a].overlap(TS[p]) and not (p == "Battery lid" and "cover" in a): hits.append((a, p))
rep["touching"] = hits
# ---- tipping: any edge of the real contact area, push at the real button ----
with bpy.data.libraries.load(os.path.join(MODELS, f"handheld-remote-stand-{SV}.blend")) as (f, t): t.objects = ["Stand"]
st = t.objects[0]; S.collection.objects.link(st); D = Matrix.Translation((0, 0, 46)) @ Matrix.Rotation(math.radians(55), 4, 'X') @ Matrix.Translation((0, 0, -13))
bpy.context.view_layer.update()
rep["dummy touches stand"] = sum(len(tree(P[n][0], D).overlap(tree(st))) for n in ("0-dummy-remote-back", "0-dummy-remote-front"))
ts = tree(st); rep["cord clips"] = {}
for d in CORDS:
    bare = clip(d, False); cord = obj("cord", rod(0, ROOF-d/2-.02, 36, 53, d/2, 65)); solo = boolean(obj("s", rod(0, ROOF-d/2-.02, 36, 53, d/2, 65)), [box(-20, 20, 0, 90, -5, 20)], 'INTERSECT')
    squeeze = bmesh.new(); squeeze.from_mesh(CLIP[d].data); x = boolean(solo, [squeeze], 'INTERSECT'); zs = [v.co.z for v in CLIP[d].data.vertices]
    rep["cord clips"][f"{d} mm cord"] = {"clip touches stand without crush ribs": len(tree(bare).overlap(ts)), "with them": len(tree(CLIP[d]).overlap(ts)), "cord squeezed mm3": round(info(x)[1]*1000, 1), "open edges": info(CLIP[d])[0], "bottom above table mm": round(min(zs), 2),
        "stand stops a pull": len(tree(CLIP[d], Matrix.Translation((0, 2, 0))).overlap(ts)) > len(tree(CLIP[d]).overlap(ts))}
def centre(o):
    n = bmesh.new(); n.from_mesh(o.data); bmesh.ops.triangulate(n, faces=n.faces); c, tot = Vector(), 0
    for f in n.faces: a, b, d = (v.co for v in f.verts); q = a.dot(b.cross(d)); tot += q; c += (a+b+d)/4*q
    n.free(); return c/tot
zmin = min(v.co.z for v in st.data.vertices); pts = [v.co.xy for v in st.data.vertices if v.co.z < zmin+.02]; hull = [pts[i] for i in convex_hull_2d(pts)]
b, v, a, l = info(st); mst = grams(v, a); cst = centre(st); REM = 105.0
def cg(coins, rem=REM): return (cst*mst + (D @ Vector((0, 75, 13)))*rem + Vector((0, 45, 9))*coins)/(mst+rem+coins), mst+rem+coins
def tips(q, f, hull, c, W):
    best = 99; mid = sum((Vector(h) for h in hull), Vector((0, 0)))/len(hull)
    for p0, p1 in zip(hull, list(hull[1:])+[hull[0]]):
        e = p1-p0
        if e.length < 1e-6: continue
        k = Vector((e.y, -e.x)).normalized(); k = k if (p0-mid).dot(k) > 0 else -k
        over = f.xy.dot(k)*q.z - f.z*(q.xy-p0).dot(k); hold = W/1000*9.81*(p0-c.xy).dot(k)
        if over > 1e-9: best = min(best, hold/over)
    return round(best, 2)
R3 = D.to_3x3(); PUSH = {"Volume up, sideways": (D @ Vector((VXO+1.1, VUP, VZ)), R3 @ Vector((-1, 0, 0))), "Volume down, sideways": (D @ Vector((sh.side_x(81.72, VZ)+1.1, 81.72, VZ)), R3 @ Vector((-1, 0, 0))),
     "Power": (D @ Vector((0, PWR, PZ+2.6)), R3 @ Vector((0, 0, -1))), "OK": (D @ Vector((0, OKY, 27)), R3 @ Vector((0, 0, -1)))}
rep["contact patch mm"] = [round(max(h[i] for h in hull)-min(h[i] for h in hull), 1) for i in (0, 1)]
rep["tips at N (clicker needs 0.98 typical, up to 1.27)"] = {f"{int(c)} g of coins": {k: tips(q, f, hull, *cg(c)) for k, (q, f) in PUSH.items()} for c in (0, 113.4)}
rep["dummy as clicker sits, coins in"] = {k: tips(q, f, hull, *cg(113.4)) for k, (q, f) in {"Volume up": (D @ Vector((VXO+1.1, VUP, VZ)), R3 @ Vector((-1, 0, 0))), "Power": (D @ Vector((0, PWR, PZ+1.1)), R3 @ Vector((0, 0, -1)))}.items()}
gd = sum(rep["pieces"][n]["grams_estimate"] for n in names if n[0] == "0"); rep["dummy print g (estimate)"] = round(gd, 1); rep["quarters to reach 105 g"] = round((REM-gd)/5.67, 1); rep["quarters that fit"] = int((CZ1-CZ0)/1.75)
rep["dummy roof over coins mm"] = [round(CZ0-max(sh.bot_z(x, CY) for x in (0, 12)), 2), round(min(sh.top_z(12, CY), sh.top_z(0, CY))-CZ1, 2)]
rep["stand print g (estimate)"] = round(mst)
json.dump(rep, open(os.path.join(OUT, "test-pieces-check.json"), "w"), indent=1); print("TEST", json.dumps(rep, indent=1))
S.collection.objects.unlink(st)
for n, (o, m) in P.items():
    ref = P["8-power-button"][0] if n[0] == "8" else o     # the two colours keep their places
    q = o.copy(); q.data = o.data.copy(); S.collection.objects.link(q); q.data.transform(m); r = [m @ v.co for v in ref.data.vertices]
    q.data.transform(Matrix.Translation((-(min(v.x for v in r)+max(v.x for v in r))/2, -(min(v.y for v in r)+max(v.y for v in r))/2, -min(v.z for v in r))))
    bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.ops.wm.stl_export(filepath=os.path.join(OUT, n+".stl"), export_selected_objects=True); q.name = "PRINT "+n

if "--no-render" in A: sys.exit(0)
# ---------- picture: every piece the way it prints ----------
for o in S.objects: o.hide_render = not o.name.startswith("PRINT ")
def mat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
GREY, GREEN = mat("print", (.30, .33, .37), .5), mat("print green", (.02, .42, .05), .4)
AT = {"0-dummy-remote-back": (-115, 40), "0-dummy-remote-front": (-50, 40), "1-screw-posts": (25, 98), "2-button-row-case-back": (25, 62), "2-button-row-case-front": (25, 40), "2-button-back-gap-0.25": (5, 18), "2-button-home-gap-0.35": (25, 18), "2-button-menu-gap-0.45": (45, 18),
      "3-tail-end-back": (95, 90), "3-tail-end-front": (95, 50), "4-battery-case-back": (-115, -85), "4-battery-cover": (-115, -115), "5-volume-back": (-45, -75), "5-volume-front": (-45, -98), "5-volume-battery-cover": (-45, -126), "5-volume-button-down": (-8, -75), "5-volume-button-up": (-8, -95),
      "6-seam-back": (35, -80), "6-seam-front": (35, -102), "8-power-button": (95, -92), "8-power-button-sign": (95, -92), "9-cord-clips": (90, -28)}
for n, (x, y) in AT.items():
    o = bpy.data.objects["PRINT "+n]; o.location = (x, y, 0); o.data.materials.clear(); o.data.materials.append(GREEN if n.endswith("sign") else GREY); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28))
for d, xy in (("0", (-82, -48)), ("1", (-14, 98)), ("2", (-14, 52)), ("3", (128, 68)), ("4", (-115, -60)), ("5", (-45, -53)), ("6", (35, -60)), ("8", (95, -70)), ("9", (90, -4))):
    c = bpy.data.curves.new("n"+d, 'FONT'); c.body = d; c.size = 15; c.align_x = 'CENTER'; c.align_y = 'CENTER'; o = bpy.data.objects.new("n"+d, c); S.collection.objects.link(o); o.location = (*xy, .1); c.materials.append(mat("ink"+d, (.02, .02, .02), .6))
me = bpy.data.meshes.new("floor"); me.from_pydata([(-3000, -3000, -.05), (3000, -3000, -.05), (3000, 3000, -.05), (-3000, 3000, -.05)], [], [(0, 1, 2, 3)]); me.materials.append(mat("floor", (.78, .79, .80), .8)); S.collection.objects.link(bpy.data.objects.new("floor", me))
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.85, .88, .92, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .5
li = bpy.data.lights.new("l", 'AREA'); li.energy = 3.2e6; li.size = 200; o = bpy.data.objects.new("l", li); S.collection.objects.link(o); o.location = (-250, -150, 420); o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 5000; d = Vector((.12, -.75, 1)).normalized(); cam.location = d*900+Vector((0, -8, 10)); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 305
S.render.engine = 'CYCLES'; S.cycles.samples = 64; S.cycles.use_denoising = True; S.view_settings.view_transform = 'Standard'; S.render.resolution_x, S.render.resolution_y = 1600, 1350; S.render.filepath = os.path.join(OUT, "test-pieces.png")
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for g in p.devices: g.use = g.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as e: print("CPU render:", e)
S.render.use_stamp_filename = False                         # keeps your folder name out of the picture
bpy.ops.render.render(write_still=True)
# ---------- picture: the stand from underneath, with a clip and cord in place ----------
S.collection.objects.link(st); 
for o in S.objects: o.hide_render = o.type in ('MESH', 'FONT')
st.hide_render = False; st.data.materials.clear(); st.data.materials.append(GREY); st.data.shade_smooth(); st.data.set_sharp_from_angle(angle=math.radians(28))
c = CLIP[4.0]; c.hide_render = False; c.data.materials.clear(); c.data.materials.append(GREEN)
q = obj("cord", rod(0, ROOF-2, 24, 125, 1.9)); q.data.materials.append(mat("cord", (.35, .42, .55), .5)); q.data.shade_smooth(); q.data.set_sharp_from_angle(angle=math.radians(40))
o = bpy.data.objects["l"]; o.location = (-150, 160, -420); o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
d = Vector((.45, .55, -1)).normalized(); cam.location = d*900+Vector((0, 45, 0)); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = 115
S.render.resolution_x, S.render.resolution_y = 1400, 1100; S.render.filepath = os.path.join(OUT, "cord-clip.png"); bpy.ops.render.render(write_still=True)
