# The curved body of the handheld remote (v05), shared by the case and the charging stand so they always match.
# One smooth skin: width, front height and back height change gently along the length, both ends round off.
# X = width (0 = middle), Y = length (0 = tail, USB end), Z = up (front). mm.
import os as _os; HERE = _os.path.dirname(_os.path.abspath(__file__)); REPO = _os.path.dirname(_os.path.dirname(HERE))
import bmesh, math
from mathutils import Vector
L, SPLIT = 153.0, 15.5                 # length; the two halves meet at the widest line
WID = [(0, 22.6), (22, 22.7), (44, 23.2), (76, 24.8), (106, 26.6), (128, 26.5), (L, 25.5)]      # half width
TOP = [(0, 24.6), (40, 25.7), (85, 26.3), (122, 25.8), (L, 25.0)]                               # front height
BOT = [(0, .6), (22, .3), (54, .9), (74, -1.5), (100, -1.9), (127, -1.8), (L, 0)]                          # back: palm swell under the battery, hollow for a finger
NX, NT, NB = 2.0, 3.6, 3.6             # how square the cross section is (2 = ellipse)
ENDS = dict(w=(24, 2.25, 39, 2.15), t=(34, 2.4, 30, 2.3), b=(8.5, 2.5, 25, 2.5))                  # rounding: tail length, power, head length, power

def spline(pts):                       # natural cubic through the points
    x = [p[0] for p in pts]; y = [p[1] for p in pts]; n = len(x); h = [x[i+1]-x[i] for i in range(n-1)]
    a = [0]*n; b = [1]*n; c = [0]*n; d = [0]*n
    for i in range(1, n-1): a[i], b[i], c[i], d[i] = h[i-1], 2*(h[i-1]+h[i]), h[i], 6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
    for i in range(1, n): m = a[i]/b[i-1]; b[i] -= m*c[i-1]; d[i] -= m*d[i-1]
    M = [0]*n
    for i in range(n-2, 0, -1): M[i] = (d[i]-c[i]*M[i+1])/b[i]
    def f(t):
        i = 0
        while i < n-2 and t > x[i+1]: i += 1
        A, B = x[i+1]-t, t-x[i]
        return (M[i]*A**3+M[i+1]*B**3)/(6*h[i]) + (y[i]/h[i]-M[i]*h[i]/6)*A + (y[i+1]/h[i]-M[i+1]*h[i]/6)*B
    return f
_w, _t, _b = spline(WID), spline(TOP), spline(BOT)
def _end(y, k):
    r0, n0, r1, n1 = ENDS[k]; c = 1.0
    for d, r, n in ((y, r0, n0), (L-y, r1, n1)):
        if d < r: c *= max(0.0, 1-(1-max(d, 0)/r)**n)**(1/n)
    return c
def dims(y): return _w(y)*_end(y, 'w'), (_t(y)-SPLIT)*_end(y, 't'), (SPLIT-_b(y))*_end(y, 'b')    # half width, height above the split, depth below
def top_z(x, y): w, h, _ = dims(y); return SPLIT + h*max(0.0, 1-abs(x/w)**NT)**(1/NT)
def bot_z(x, y): w, _, h = dims(y); return SPLIT - h*max(0.0, 1-abs(x/w)**NB)**(1/NB)
def side_x(y, z):
    w, t, b = dims(y); h, n = (t, NT) if z > SPLIT else (b, NB); return w*max(0.0, 1-abs((z-SPLIT)/h)**n)**(1/n)

M_ = 44
_ys = [22*(i/M_)**2.4 for i in range(1, M_+1)] + [22+i*(L-22-46)/44 for i in range(1, 44)] + [L-46*(i/60)**2.4 for i in range(60, 0, -1)]
def point(y, th, side, d):             # skin point pushed in by d (negative = out)
    w, t, b = dims(y); h, n = (t, NT) if side > 0 else (b, NB); e = 1e-4*min(1, y, L-y)
    w1, t1, b1 = dims(y-e); w2, t2, b2 = dims(y+e); dw = (w2-w1)/(2*e); dh = ((t2-t1) if side > 0 else (b2-b1))/(2*e)
    c, s = math.cos(th), max(0.0, math.sin(th)); u, v = abs(c)**(2/n), s**(2/n); sg = 1 if c >= 0 else -1
    if th in (0, math.pi): v = 0.0; u = 1.0
    N = Vector((sg*u**(n-1)/w, -(u**n*dw/w + v**n*dh/h), side*v**(n-1)/h)).normalized()
    return Vector((sg*u*w, y, SPLIT+side*v*h)) - N*d
K = 72
def shell(bm, side, d):
    rows = [[bm.verts.new(point(y, math.pi*k/K, side, d)) for k in range(K+1)] for y in _ys]
    p0, p1 = bm.verts.new((0, d, SPLIT)), bm.verts.new((0, L-d, SPLIT))
    for a, b in zip(rows, rows[1:]):
        for k in range(K): bm.faces.new((a[k], a[k+1], b[k+1], b[k]))
    for k in range(K): bm.faces.new((p0, rows[0][k+1], rows[0][k])); bm.faces.new((p1, rows[-1][k], rows[-1][k+1]))
def solid(side, d=0.0, ext=0.0):       # side 1 = front half, -1 = back half, 0 = whole body; ext = extra past the split line
    bm = bmesh.new()
    if side == 0:
        shell(bm, 1, d); shell(bm, -1, d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    else:
        shell(bm, side, d); e = [e for e in bm.edges if e.is_boundary]
        if ext:
            g = bmesh.ops.extrude_edge_only(bm, edges=e)["geom"]; bmesh.ops.translate(bm, vec=(0, 0, -side*ext), verts=[v for v in g if isinstance(v, bmesh.types.BMVert)])
            e = [e for e in bm.edges if e.is_boundary]
        bmesh.ops.contextual_create(bm, geom=e)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def outline(d, z0, z1):                # the outside line where the halves meet, pushed in by d, as a straight-sided block
    r = [point(y, 0.0, -1, d) for y in _ys]; pts = [(0, d)] + [(p.x, p.y) for p in r] + [(0, L-d)] + [(-p.x, p.y) for p in reversed(r)]
    return prism(pts, z0, z1)
def prism(pts, z0, z1):
    bm = bmesh.new(); a = [bm.verts.new((x, y, z0)) for x, y in pts]; b = [bm.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
    bm.faces.new(a); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

# ---------- button shapes: a distance rule (0 on the edge, minus inside), so openings, lips and caps all match ----------
def circle(r): return lambda x, y: math.hypot(x, y)-r
def rbox(a, b, r):
    def f(x, y): p, q = abs(x)-a+r, abs(y)-b+r; return math.hypot(max(p, 0), max(q, 0)) + min(max(p, q), 0) - r
    return f
def melt(f, g, k):                     # two shapes joined with a soft inside corner
    def m(x, y): a, b = f(x, y), g(x, y); h = max(k-abs(a-b), 0)/k; return min(a, b) - h*h*k/4
    return m
def ring(f, level, n=128, far=40):
    out = []
    for i in range(n):
        c, s = math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n); lo, hi = 0.0, far
        for _ in range(40):
            m = (lo+hi)/2; lo, hi = (m, hi) if f(m*c, m*s) < level else (lo, m)
        out.append((lo*c, lo*s))
    return out
def cap(f, cx, cy, base, surf, edge):  # solid button: flat bottom at base, top follows surf(x, y), edge rounded over
    bm = bmesh.new(); rows = []
    def row(r, zf): rows.append([bm.verts.new((cx+x, cy+y, zf(cx+x, cy+y))) for x, y in r])
    row(ring(f, 0), lambda x, y: base)
    for i in range(8):
        a = math.pi/2*i/7; row(ring(f, -edge*(1-math.cos(a))), lambda x, y, dz=edge*(1-math.sin(a)): surf(x, y)-dz)
    last = ring(f, -edge)
    for k in (.88, .76, .64, .52, .4, .28, .15): row([(x*k, y*k) for x, y in last], surf)
    c = bm.verts.new((cx, cy, surf(cx, cy))); n = len(last)
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    for i in range(n): bm.faces.new((rows[-1][i], rows[-1][(i+1) % n], c))
    bm.faces.new(rows[0]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def ring_cap(f, cx, cy, z0, surf, edge, lip, hole, hole_low, step):     # one-piece pad with a hole through the middle for its own button
    bm = bmesh.new(); rows = []; n = 128
    def row(r, zf): rows.append([bm.verts.new((cx+x, cy+y, zf(cx+x, cy+y))) for x, y in r])
    flat = lambda z: (lambda x, y: z)
    row(ring(f, lip), flat(z0)); row(ring(f, lip), flat(z0+1)); row(ring(f, 0), flat(z0+1))
    for i in range(8):
        a = math.pi/2*i/7; row(ring(f, -edge*(1-math.cos(a))), lambda x, y, dz=edge*(1-math.sin(a)): surf(x, y)-dz)
    last, inner = ring(f, -edge), ring(circle(hole), 0)
    for k in (.15, .3, .45, .6, .75, .88): row([(a[0]+(b[0]-a[0])*k, a[1]+(b[1]-a[1])*k) for a, b in zip(last, inner)], surf)
    row(ring(circle(hole+.35), 0), surf); row(inner, lambda x, y: surf(x, y)-.35); row(inner, flat(z0+step)); row(ring(circle(hole_low), 0), flat(z0+step)); row(ring(circle(hole_low), 0), flat(z0))
    for a, b in zip(rows, rows[1:]+rows[:1]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
