# Handheld remote: adds the battery plug, the extra small parts and every wire between boards, finds a real path for each wire
# inside the closed case, checks nothing overlaps, writes a cutting list and draws two pictures.
# blender -b --factory-startup --python route_wires.py -- [--no-render]
# Not drawn: the short jumpers that lie flat under each button board. Wires stay out of that layer (JUMP) so there is room for them.
import bpy, bmesh, heapq, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); VER = "v2"
bpy.ops.wm.open_mainfile(filepath=R + rf"\cad\models\handheld-remote-{VER}.blend"); S = bpy.context.scene
RENDER = "--no-render" not in sys.argv
WIRE, LEAD = .8, 1.3                 # outside of the thin wire (30 AWG silicone, typical) and of the battery's own leads (guess)
FXL, FY, FTOP = -11.43, 5.3, 5.0+1.57
PCB_Z, PCB_T = 14.6, 1.6; ZT = PCB_Z+PCB_T; JUMP = 1.2          # flat jumpers under the boards get this much height
O = {o.name: o for o in S.objects if o.type == 'MESH'}
def mat(n, c):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .45; m.diffuse_color = (*c, 1); return m
COL = {"signal": mat("w-signal", (.75, .50, .04)), "3V": mat("w-3v", (.65, .03, .02)), "GND": mat("w-gnd", (.015, .015, .018)), "sensor": mat("w-sensor", (.05, .22, .65)), "wake": mat("w-wake", (.35, .06, .50)), "5V": mat("w-5v", (.80, .20, .02)),
       "plug": mat("plug", (.80, .79, .74)), "diode": mat("diode", (.45, .16, .05)), "res": mat("res2", (.70, .52, .30))}
def add(name, bm, m):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(COL[m]); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); O[name] = o; return o
def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.transform(bm, matrix=Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)) @ Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)), verts=bm.verts); return bm
def rod(c, d, ln, r):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=ln); bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Vector((0, 0, 1)).rotation_difference(Vector(d)).to_matrix().to_4x4(), verts=bm.verts); return bm
def tree(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def bbox(o): v = [o.matrix_world @ p.co for p in o.data.vertices]; return [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]

# ---------- battery plug (JST PH drawing: mated plug ends 2.0 mm outside the socket, 4.8 mm high; width 5.8 is typical) ----------
SOCK_X, SOCK_Y = -11.14, FY+10.922
OUT_X = SOCK_X-2.0
add("Battery plug", box(OUT_X, SOCK_X-.15, SOCK_Y-2.9, SOCK_Y+2.9, 6.85, 6.85+4.5), "plug")
# ---------- extra small parts on the button boards, wherever there is room ----------
base = {n: tree(o) for n, o in O.items() if not n.startswith("Button board")}
taken = []; HOLES = []
for n, o in O.items():                      # holes already used by the resistors
    if n.startswith('Resistor'):
        lo, hi = bbox(o); ax = 0 if hi[0]-lo[0] > hi[1]-lo[1] else 1
        for s in (-4, 4): c = [(a+b)/2 for a, b in zip(lo, hi)]; c[ax] += s; HOLES.append(Vector((c[0], c[1], 0)))
HOLES += [Vector((sum(q)/2 for q in zip(*bbox(O['Leg Play 0'])))) + Vector((-2.54, 0, 0))]
for h in HOLES: h.z = 0
def seat(name, ln, r, kind, areas, pitch):
    for (x0, x1, y0, y1) in areas:
        for y in np.arange(y0, y1, .635):
            for x in np.arange(x0, x1, .635):
                for d in ((1, 0, 0), (0, 1, 0)):
                    c = Vector((float(x), float(y), ZT+r+.1)); ends = [c+Vector(d)*s*pitch/2 for s in (-1, 1)]
                    if not all(x0-1 <= e.x <= x1+1 and y0-1 <= e.y <= y1+1 for e in ends): continue
                    ln2 = pitch+1.2                                       # body plus its bent leads
                    tb = rod(c, d, ln2, r+.25); t = BVHTree.FromBMesh(tb); tb.free()
                    if any(t.overlap(b) for b in base.values()) or any(t.overlap(b) for b in taken): continue
                    # the holes must miss the clicker legs underneath
                    if any((Vector((e.x, e.y, 0))-Vector((*[sum(q)/2 for q in zip(*bbox(o))][:2], 0))).length < 1.9 for e in ends for n, o in O.items() if n.startswith("Leg") and "Vol" not in n): continue
                    if any((Vector((e.x, e.y, 0))-h).length < 1.9 for e in ends for h in HOLES): continue
                    HOLES.extend(Vector((e.x, e.y, 0)) for e in ends)
                    taken.append(t); add(name, rod(c, d, ln, r), kind); return ends
    raise SystemExit("NO ROOM for "+name)
A = (-18.5, 18.5, 67, 130); B = (-16.5, 16.5, 53, 62)
E = {}
E["D Previous"] = seat("Diode Previous", 3.04, .8, "diode", [B, A], 5.08); E["D Next"] = seat("Diode Next", 3.04, .8, "diode", [B, A], 5.08)
E["D Menu"] = seat("Diode Menu", 3.04, .8, "diode", [A], 5.08); E["D Motion"] = seat("Diode Motion", 3.04, .8, "diode", [A], 5.08)
E["R Wake"] = seat("Resistor Wake", 6.3, 1.15, "res", [A], 8.0); E["R Charge 100k"] = seat("Resistor Charge 100k", 6.3, 1.15, "res", [A], 8.0); E["R Charge 150k"] = seat("Resistor Charge 150k", 6.3, 1.15, "res", [A], 8.0)

# ---------- where wires start and end ----------
J1 = ["DB", "TX", "RX", "MI", "MO", "SCK", "A5", "A4", "A3", "A2", "A1", "A0", "GND", "3Vb", "3V", "RST"]; J3 = ["BAT", "EN", "USB", "13", "12", "11", "10", "9", "6", "5", "SCL", "SDA"]
def pad(n):
    return Vector((FXL+22.86-1.27, FY+44.45-2.54*J1.index(n), FTOP)) if n in J1 else Vector((FXL+22.86-21.59, FY+16.51+2.54*J3.index(n), FTOP))
def leg(n, i): lo, hi = bbox(O[f"Leg {n} {i}"]); return (Vector((lo[0], (lo[1]+hi[1])/2, (lo[2]+hi[2])/2)), Vector((-1, 0, 0))) if "Vol" in n else (Vector(((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2])), Vector((0, 0, -1)))
def under(p): return Vector((p.x, p.y, PCB_Z)), Vector((0, 0, -1))
def beside(n, i, dx, dy): p, d = leg(n, i); return (p+Vector((0, dx, dy)), d) if 'Vol' in n else under(p+Vector((dx, dy, 0)))          # the next hole over, joined to the leg by a flat jumper
def res(n, s):
    lo, hi = bbox(O["Resistor "+n]); c = [(a+b)/2 for a, b in zip(lo, hi)]; ax = 0 if hi[0]-lo[0] > hi[1]-lo[1] else 1; c[ax] += s*4.0; return under(Vector(c))
def sens(x, y): return Vector((-11.43+x, 133.2+y, 10.0+1.6)), Vector((0, 0, 1))
def F(n): return pad(n), Vector((0, 0, 1))
PIN = {"Up": "A0", "Down": "A1", "Left": "A2", "Right": "A3", "OK": "A4", "Back": "A5", "Home": "12", "Menu": "SCK", "Play": "11", "Previous": "MO", "Next": "MI", "VolDown": "9", "VolUp": "6", "Power": "10"}
NETS = [(f"{n} button", "signal", F(p), leg(n, 0)) for n, p in PIN.items()]
NETS += [("Ground to the small board", "GND", F("GND"), leg("Previous", 3)), ("Ground, small board to big board", "GND", leg("Next", 3), leg("Menu", 3)), ("Ground to the volume board", "GND", leg("Right", 3), leg("VolUp", 3)), ("Ground to the motion sensor", "GND", leg("Power", 3), sens(19.05, 11.43)),
         ("3V to the small board", "3V", F("3V"), res("Previous", -1)), ("3V, small board to big board", "3V", res("Next", 1), res("Menu", 1)), ("3V to the motion sensor", "3V", res("Power", 1), sens(16.51, 11.43)),
         ("Sensor SDA", "sensor", F("SDA"), sens(13.97, 11.43)), ("Sensor SCL", "sensor", F("SCL"), sens(11.43, 11.43)), ("Sensor INT1 to its diode", "wake", sens(8.89, 1.27), under(E["D Motion"][1])),
         ("Wake line, pin 5 to the big board", "wake", F("5"), under(E["D Motion"][0])),
         ("Play to its resistor", "signal", beside("Play", 0, -2.54, 0), res("Play", 1)), ("Volume down to its resistor", "signal", beside("VolDown", 0, 2.54, 0), res("VolDown", 1)), ("Volume up to its resistor", "signal", beside("VolUp", 0, 2.54, 0), res("VolUp", 1)),
         ("Charge sensing, USB pin", "5V", F("USB"), under(E["R Charge 100k"][0])), ("Charge sensing, RX pin", "signal", F("RX"), under(E["R Charge 150k"][0]))]
BAT = [("Battery lead, black", "GND", (Vector((OUT_X, SOCK_Y-1, 9.1)), Vector((-1, 0, 0))), (Vector((-6.2, 69.0, 5.5)), Vector((0, -1, 0)))), ("Battery lead, red", "3V", (Vector((OUT_X, SOCK_Y+1, 9.1)), Vector((-1, 0, 0))), (Vector((-3.8, 69.0, 5.5)), Vector((0, -1, 0))))]
on_small = {n: min(E["D "+n][0].y, E["D "+n][1].y) < 64 for n in ("Previous", "Next")}
if any(on_small.values()): NETS.append(("Wake line, small board to big board", "wake", under(E["D Next" if on_small["Next"] else "D Previous"][0]), under(E["D Menu"][0])))
NETS += [(f"{n} to its diode", "wake", leg(n, 0), under(E["D "+n][1])) for n in ("Previous", "Next") if not on_small[n]]

# ---------- the free space, as a grid ----------
g = .4; X0, Y0, Z0 = -25.6, 8.0, 0.0; NX, NY, NZ = 128, 350, 66
STAT = [n for n in O]
allm = bmesh.new()
for n in STAT: k = O[n].data.copy(); k.transform(O[n].matrix_world); allm.from_mesh(k)
T = BVHTree.FromBMesh(allm); allm.free()
D = np.full((NX, NY, NZ), 9.0, dtype=np.float32)
for i in range(NX):
    for j in range(NY):
        for k in range(NZ):
            h = T.find_nearest((X0+i*g, Y0+j*g, Z0+k*g), 1.6)
            if h[0] is not None: D[i, j, k] = h[3]
W = np.full_like(D, 9.0)                     # distance to wires already placed, minus their radius
UB = np.zeros(D.shape, bool)
for x0, x1, y0, y1 in ((-18.2, 18.2, 51.7, 63.2), (-20.2, 20.2, 64.8, 132.8)):
    UB[int((x0-X0)/g):int((x1-X0)/g)+2, int((y0-Y0)/g):int((y1-Y0)/g)+2, int(np.ceil((PCB_Z-JUMP-Z0)/g)):int((PCB_Z-Z0)/g)+1] = True
gx, gy, gz = (np.arange(n)*g+o for n, o in ((NX, X0), (NY, Y0), (NZ, Z0)))
ANT = np.zeros(D.shape, bool)                # over the Wi-Fi antenna: wires go around it unless they must end there
ANT[int((-8.2-X0)/g):int((8.2-X0)/g)+1, int((51.0-Y0)/g):int((59.0-Y0)/g)+1, :] = True
_x, _y, _z = np.meshgrid(gx, gy, gz, indexing='ij')
VBX = bbox(O['Volume board'])[1][0]
HIGH = (_z > PCB_Z-.2) & ~((_x > 12) & (_x < 23.5) & (_y > 93) & (_y < 101))      # stay under the button boards, away from moving buttons (one ground wire has to climb to the volume board)
MOVE = (_x > VBX-.3) & (_y > 75.5) & (_y < 97.4)                                  # nothing between the volume clickers and their buttons
UB[(_x > VBX-1.6-3.6) & (_x < VBX+.5) & (_y > 77.2) & (_y < 96.8)] = False      # the notch in the big board is open, so a wire may drop through it
UB |= HIGH | MOVE
def idx(p): return tuple(int(round(v)) for v in ((p.x-X0)/g, (p.y-Y0)/g, (p.z-Z0)/g))
def pos(c): return Vector((X0+c[0]*g, Y0+c[1]*g, Z0+c[2]*g))
NB = [(a, b, c, math.sqrt(a*a+b*b+c*c)) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
def place(path, r):
    for a, b in zip(path, path[1:]):
        n = max(1, int((b-a).length/.25))
        for q in range(n+1):
            p = a.lerp(b, q/n); i, j, k = idx(p); s = slice(max(0, i-5), i+6), slice(max(0, j-5), j+6), slice(max(0, k-5), k+6)
            dd = np.sqrt((gx[s[0]][:, None, None]-p.x)**2+(gy[s[1]][None, :, None]-p.y)**2+(gz[s[2]][None, None, :]-p.z)**2)-r; W[s] = np.minimum(W[s], dd)
def exit_pt(end, r, ok):                      # step straight away from the solder point until there is free space
    p, d = end
    for q in range(4, 40):
        e = p+d*(.1+q*.2)
        if ok[idx(e)]: return e
def route(a, b, r, clear=.2, gap=.32):
    ok = (D > r+clear) & (W > r+gap) & ~UB; pa, pb = exit_pt(a, r, ok), exit_pt(b, r, ok)
    if pa is None or pb is None: return None, "no way out of "+("start" if pa is None else "end")
    s, t = idx(pa), idx(pb); best = {s: 0.0}; prev = {}; hq = [(0, s)]; done = set()
    while hq:
        _, c = heapq.heappop(hq)
        if c == t: break
        if c in done: continue
        done.add(c)
        for dx, dy, dz, w in NB:
            n = (c[0]+dx, c[1]+dy, c[2]+dz)
            if not (0 <= n[0] < NX and 0 <= n[1] < NY and 0 <= n[2] < NZ) or not ok[n]: continue
            v = best[c]+w*(1.0 if D[n] > r+.5 else 1.25)*(9.0 if ANT[n] else 1.0)
            if v < best.get(n, 1e9): best[n] = v; prev[n] = c; heapq.heappush(hq, (v+math.dist(n, t), n))
    else: return None, "no path"
    path = [t]
    while path[-1] != s: path.append(prev[path[-1]])
    pts = [pos(c) for c in path[::-1]]
    def clearline(p, q):
        n = int((q-p).length/.15)+1; return all(ok[idx(p.lerp(q, k/n))] and not ANT[idx(p.lerp(q, k/n))] for k in range(n+1))
    out = [pts[0]]; i = 0
    while i < len(pts)-1:
        j = min(len(pts)-1, i+120)
        while j > i+1 and not clearline(pts[i], pts[j]): j -= 1
        out.append(pts[j]); i = j
    full = [a[0]+a[1]*.12] + ([pa] if (pa-out[0]).length > .05 else []) + out + ([pb] if (pb-out[-1]).length > .05 else []) + [b[0]+b[1]*.12]
    for _ in range(2):                        # soften the corners a little
        z = [full[0]]
        for p, q in zip(full, full[1:]): f = min(.25, .3/max(.01, (q-p).length)); z += [p.lerp(q, f), p.lerp(q, 1-f)]
        full = z+[full[-1]]
    return full, None
def tube(name, path, r, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(path)-1)
    for q, p in zip(sp.points, path): q.co = (*p, 1)
    o = bpy.data.objects.new(name, cu); S.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    me.materials.clear(); me.materials.append(COL[m]); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); O[name] = o; return o
jobs = [(n, m, a, b, LEAD/2) for n, m, a, b in BAT] + sorted([(n, m, a, b, WIRE/2) for n, m, a, b in NETS], key=lambda j: (j[2][0]-j[3][0]).length)
# keep the space right at every solder point free for its own wire
order = jobs; WN = []; fails = []; LEN = {}
for attempt in range(12):
    W[:] = 9; WN = []; fails = []
    for n, m, a, b, r in order:
        hold = W.copy()
        for n2, m2, a2, b2, r2 in order:
            if n2 != n and n2 not in {w[0] for w in WN}:
                for e in (a2, b2): place([e[0]+e[1]*.1, e[0]+e[1]*1.4], r2)
        p, why = route(a, b, r); W[:] = hold
        if p is None: fails.append((n, why)); continue
        place(p, r); WN.append((n, m, p, r))
    print("TRY", attempt, "placed", len(WN), "failed", fails)
    if not fails: break
    bad = {f[0] for f in fails}; order = [j for j in order if j[0] in bad] + [j for j in order if j[0] not in bad]
for n, m, p, r in WN: tube("Wire "+n, p, r, m); LEN[n] = sum((q-w).length for w, q in zip(p, p[1:]))
# ---------- overlap check, new parts against everything ----------
TR = {n: tree(o) for n, o in O.items()}; BB = {n: bbox(o) for n, o in O.items()}; new = [n for n in O if n.startswith(("Wire", "Diode", "Battery plug", "Resistor Wake", "Resistor Charge"))]; bad = []; pairs = 0
for i, a in enumerate(new):
    for b in O:
        if a == b or (b in new and new.index(b) < i): continue
        pairs += 1
        if any(BB[a][0][q] > BB[b][1][q] or BB[b][0][q] > BB[a][1][q] for q in range(3)): continue
        h = TR[a].overlap(TR[b])
        if h: bad.append((a, b, len(h)))
trap = bpy.data.objects["Battery"].copy(); trap.data = trap.data.copy(); trap.data.transform(Matrix.Translation((0, -8, 0))); trapped = any(TR[n].overlap(tree(trap)) for n in new if "Battery lead" in n)
rep = {"battery plug": {"sticks out past the socket mm": 2.0, "end of plug to wall mm": round(-OUT_X and min(TR["Case bottom"].find_nearest(Vector((OUT_X, SOCK_Y+s, z)))[3] for s in (-2.9, 0, 2.9) for z in (6.85, 9, 11.35)), 2), "plug to case top mm": round(min(TR["Case top"].find_nearest(Vector((x, SOCK_Y+s, 11.35)))[3] for x in (OUT_X, SOCK_X) for s in (-2.9, 2.9)), 2)},
       "wires wanted": len(jobs), "wires placed": len(WN), "not placed": fails, "pairs checked": pairs, "overlaps": bad, "check catches a deliberate clash": trapped,
       "wires over the antenna": [n for n, m, p, r in WN if any(ANT[idx(q)] for a, b in zip(p, p[1:]) for q in (a.lerp(b, k/8) for k in range(9)))], "wire outside mm (assumed)": WIRE, "battery lead outside mm (guess)": LEAD, "lengths mm": {n: round(v) for n, v in LEN.items()}, "cut to mm (length + 25 to strip and work with)": {n: int(math.ceil((v+25)/5)*5) for n, v in LEN.items() if "Battery" not in n}, "battery lead needed mm": round(max([v for n, v in LEN.items() if "Battery" in n] or [0]))}
json.dump(rep, open(R + rf"\print\wires-check-{VER}.json", "w"), indent=1); print("WIRES", json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=R + rf"\cad\models\handheld-remote-wired-{VER}.blend")
if not RENDER: sys.exit(0)
# ---------- pictures ----------
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .82, .85, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7
for loc, e, s in (((-160, -80, 330), 1.3e6, 190), ((220, 160, 260), 9e5, 160)):
    li = bpy.data.lights.new("l", 'AREA'); li.energy = e; li.size = s; o = bpy.data.objects.new("l", li); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 70, 10))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 5000
S.render.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as e: print("CPU render:", e)
S.view_settings.view_transform = 'Standard'
def shot(name, hide, tgt, d, sc, rs):
    for o in S.objects:
        if o.type == 'MESH': o.hide_render = o.name.startswith(hide)
    cam.location = Vector(tgt)+Vector(d).normalized()*900; cam.rotation_euler = (0, 0, 0) if d[2] == 1 else (-Vector(d)).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = sc; S.render.resolution_x, S.render.resolution_y = rs
    S.render.filepath = R + rf"\pictures\remote-{name}-{VER}.png"; bpy.ops.render.render(write_still=True)
TOPS = ("Case top", "Cap", "Cross", "Icon", "Vicon")
shot("wires-boards-hidden", TOPS + ("Button board", "Switch", "Plunger", "Resistor", "Diode"), (0, 76.5, 10), (0, -.0001, 1), 164, (1000, 2200))
shot("wires-and-plug", TOPS + ("Button board", "Switch", "Plunger", "Resistor", "Diode", "Leg"), (0, 34, 8), (-.75, -.9, 1.25), 74, (1400, 1200))
