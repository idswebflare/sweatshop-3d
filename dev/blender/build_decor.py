"""Penthouse decor catalogue. Every item is built around its slot origin (game coords, floor at y=0, front = -z)
and exported as a node named '<slot>_<tier>'. Parts that move in game are separate nodes '<slot>_<tier>__spin',
'__bob', '__swim'. Materials are named; the game swaps them for shared PBR materials."""
import sys, math, os, random
sys.path.insert(0, '/home/claude/blend')
import bpy, bmesh
from mathutils import Vector, Matrix
from blib import *

OUT = '/home/claude/blend/out'
sc = reset()
random.seed(7)
PAL = {'leather': (.45, .22, .1), 'velvet': (.08, .3, .22), 'boucle': (.88, .86, .82), 'blackleather': (.04, .04, .045), 'gold': (1, .76, .33), 'brass': (.75, .55, .28),
       'chrome': (.85, .86, .88), 'walnut': (.28, .16, .09), 'oak': (.55, .4, .25), 'marble': (.92, .91, .89), 'blackmarble': (.05, .05, .06), 'glass': (.7, .8, .85),
       'crystal': (.9, .95, 1), 'lacquer': (.02, .02, .025), 'whitelacquer': (.95, .95, .94), 'onyx': (1, .62, .25), 'led': (1, .9, .7), 'fabric': (.35, .37, .4),
       'rug0': (.5, .5, .5), 'rug1': (.5, .2, .15), 'rug2': (.6, .55, .6), 'rug3': (.6, .5, .3), 'paintmint': (.55, .85, .75), 'paintred': (.6, .03, .04),
       'paintblue': (.02, .05, .15), 'rubber': (.02, .02, .02), 'tint': (.03, .04, .05), 'amethyst': (.45, .15, .7), 'rock': (.3, .29, .28), 'water': (.2, .5, .7),
       'sand': (.85, .78, .6), 'coral': (.95, .4, .35), 'coral2': (.95, .75, .2), 'fish': (1, .5, .1), 'fish2': (.2, .6, 1), 'shark': (.42, .46, .5), 'screen': (.2, .5, 1),
       'keys': (.95, .95, .92), 'keysblack': (.02, .02, .02), 'bottle': (.15, .35, .2), 'bottle2': (.5, .25, .08), 'bottle3': (.85, .85, .8), 'champagne': (.95, .85, .5),
       'stoneplinth': (.12, .12, .13), 'white': (.95, .95, .95), 'velvetred': (.4, .03, .06), 'globe': (1, .95, .85), 'wood': (.4, .26, .15), 'darkmetal': (.1, .1, .11), 'diamond': (.95, .98, 1)}
def MM(n): return mat(n, PAL[n])

items = {}       # node name -> list of objects (joined per node at the end)
cur = None
def node(n):
    global cur; cur = n; items.setdefault(n, []); return n
def A(o): items[cur].append(o); return o

# ---------------- extra primitives ----------------
def mkobj(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o

def lathe(name, prof, m, x=0, y=0, z=0, seg=24, rot=(0, 0, 0), cap=True):
    """prof: list of (r, y) from bottom to top, revolved around game Y"""
    bm = bmesh.new(); rings = []
    for (r, yy) in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), yy)) for i in range(seg)])
    for j in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]))
    if cap:
        if prof[0][0] > 1e-4: bm.faces.new(rings[0][::-1])
        if prof[-1][0] > 1e-4: bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mkobj(name, bm, m)
    o.matrix_world = Matrix.Translation(V(x, y, z)) @ game_rot(*rot)
    return o

def prism(name, pts, z0, z1, m, x=0, y=0, z=0, bev=0.0, seg=2, rot=(0, 0, 0)):
    """2D outline pts (gx, gy) extruded along game z from z0 to z1"""
    bm = bmesh.new()
    a = [bm.verts.new((px, -z0, py)) for (px, py) in pts]; b = [bm.verts.new((px, -z1, py)) for (px, py) in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(a); bm.faces.new(b[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    o = mkobj(name, bm, m)
    o.matrix_world = Matrix.Translation(V(x, y, z)) @ game_rot(*rot)
    return o

def ico(name, r, x, y, z, m, sub=1, sx=1, sy=1, sz=1, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.scale(bm, vec=Vector((sx, sz, sy)), verts=bm.verts)
    o = mkobj(name, bm, m); o.matrix_world = Matrix.Translation(V(x, y, z)) @ game_rot(*rot); return o

def rbox(w, h, d, x, y, z, m, bev=.03, seg=3, rot=(0, 0, 0)): return A(box('b', w, h, d, x, y, z, MM(m), bev=bev, seg=seg, rot=rot))
def rcyl(r1, r2, h, x, y, z, m, seg=20, rot=(0, 0, 0)): return A(cyl('c', r1, r2, h, x, y, z, MM(m), seg=seg, rot=rot))
def rsph(r, x, y, z, m, sx=1, sy=1, sz=1, seg=20, rings=12, rot=(0, 0, 0)): return A(sph('s', r, x, y, z, MM(m), sx=sx, sy=sy, sz=sz, seg=seg, rings=rings, rot=rot))
def rtor(R_, r, x, y, z, m, seg=32, rseg=10, rot=(0, 0, 0), arc=2 * math.pi): return A(torus('t', R_, r, x, y, z, MM(m), seg=seg, rseg=rseg, rot=rot, arc=arc))
def legs(pts, h, r, m, y0=0):
    for (x, z) in pts: rcyl(r, r * .8, h, x, y0 + h / 2, z, m, seg=12)

# ================= SOFA (slot origin = sofa centre; faces -z) =================
def sofa_basic(cm, w=3.0, d=1.0, legm='darkmetal'):
    rbox(w, .22, d, 0, .3, 0, cm, bev=.06)
    rbox(w, .55, .24, 0, .63, d / 2 - .12, cm, bev=.08)
    for sx in (-1, 1): rbox(.22, .4, d, sx * (w / 2 - .11), .55, 0, cm, bev=.08)
    n = 2 if w < 3.2 else 3; cw = (w - .44) / n
    for i in range(n):
        cx = -w / 2 + .22 + cw * (i + .5)
        rbox(cw - .03, .16, d - .3, cx, .49, -.1, cm, bev=.06, seg=4)
        rbox(cw - .05, .46, .2, cx, .78, d / 2 - .3, cm, bev=.08, seg=4, rot=(-.18, 0, 0))
    legs([(sx * (w / 2 - .1), sz * (d / 2 - .1)) for sx in (-1, 1) for sz in (-1, 1)], .19, .025, legm)
node('sofa_0'); sofa_basic('leather')
node('sofa_1')  # emerald velvet sectional with chaise + brass plinth
rbox(3.8, .08, 1.1, 0, .06, 0, 'brass', bev=.01); rbox(1.1, .08, 1.3, -1.35, .06, -1.15, 'brass', bev=.01)
rbox(3.8, .3, 1.1, 0, .25, 0, 'velvet', bev=.08); rbox(1.1, .3, 1.3, -1.35, .25, -1.15, 'velvet', bev=.08)
rbox(3.8, .62, .28, 0, .7, .41, 'velvet', bev=.1, seg=4)
rbox(.28, .62, 1.1, 1.76, .55, 0, 'velvet', bev=.1, seg=4)
for i, cx in enumerate((-1.2, 0, 1.15)):
    rbox(1.15, .18, .8, cx, .48, -.1, 'velvet', bev=.08, seg=4); rbox(1.1, .5, .22, cx, .85, .2, 'velvet', bev=.1, seg=4, rot=(-.2, 0, 0))
rbox(1.05, .18, 1.25, -1.35, .48, -1.15, 'velvet', bev=.08, seg=4)
for cx in (-1.7, 1.5): rbox(.45, .45, .14, cx, .78, .1, 'brass', bev=.06, seg=4, rot=(-.25, 0, .3 * (1 if cx > 0 else -1)))
node('sofa_2')  # cloud curve: boucle crescent
def crescent(name, R0, R1, a0, a1, y0, y1, m, seg=28, bevv=.1):
    bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * i / seg); c, s = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(V(r * c, yy, r * s - 1.9)) for (r, yy) in [(R0, y0), (R1, y0), (R1, y1), (R0, y1)]])
    for i in range(seg):
        for k in range(4): bm.faces.new((rings[i][k], rings[i][(k + 1) % 4], rings[i + 1][(k + 1) % 4], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevv, segments=4, profile=.5, affect='EDGES', clamp_overlap=True)
    return A(mkobj(name, bm, MM(m)))
crescent('cs', 1.45, 2.45, 50, 130, .04, .45, 'boucle'); crescent('cb', 2.15, 2.5, 46, 134, .4, .95, 'boucle', bevv=.14)
for a in (68, 90, 112):
    aa = math.radians(a); rsph(.34, 2.0 * math.cos(aa), .62, 2.0 * math.sin(aa) - 1.9, 'boucle', sx=1.2, sy=.55, sz=.8)
node('sofa_3')  # black tufted chesterfield, gold piping + feet
rbox(3.2, .3, 1.05, 0, .32, 0, 'blackleather', bev=.05)
rbox(3.2, .5, .26, 0, .72, .4, 'blackleather', bev=.05)
for sx in (-1, 1):
    rcyl(.24, .24, 1.08, sx * 1.6, .66, 0, 'blackleather', seg=20, rot=(math.pi / 2, 0, 0))
    rbox(.36, .4, 1.05, sx * 1.6, .42, 0, 'blackleather', bev=.04)
    rtor(.24, .018, sx * 1.6, .66, -.54, 'gold', seg=24, rseg=6, rot=(0, 0, 0))
for i in range(9):
    for k in range(2):
        rsph(.025, -1.28 + i * .32 + (k * .16), .62 + k * .18, .265, 'gold', seg=8, rings=6)
for i in range(3): rbox(.98, .16, .8, -1.0 + i * 1.0, .53, -.06, 'blackleather', bev=.06, seg=4)
rbox(3.24, .03, .03, 0, .975, .4, 'gold', bev=.01); rbox(3.24, .03, .03, 0, .17, -.52, 'gold', bev=.01)
for (x, z) in [(sx * 1.45, sz * .4) for sx in (-1, 1) for sz in (-1, 1)]:
    A(lathe('foot', [(.05, 0), (.07, .06), (.04, .17), (.06, .18)], MM('gold'), x, 0, z, seg=12))

# ================= COFFEE TABLE =================
node('table_0'); rbox(1.6, .06, .8, 0, .41, 0, 'walnut', bev=.02); legs([(sx * .7, sz * .32) for sx in (-1, 1) for sz in (-1, 1)], .38, .03, 'walnut')
rbox(1.5, .03, .7, 0, .14, 0, 'walnut', bev=.01)
node('table_1'); A(lathe('mt', [(0, 0), (.36, 0), (.36, .02), (.3, .06), (.26, .3), (.7, .32), (.72, .36), (.72, .42), (.68, .44), (0, .44)], MM('marble'), seg=40))
node('table_2'); rbox(1.6, .025, .85, 0, .42, 0, 'glass', bev=.006, seg=2)
for sx in (-1, 1):
    rbox(.03, .03, .8, sx * .72, .4, 0, 'brass', bev=.008); rbox(.03, .03, .8, sx * .72, .03, 0, 'brass', bev=.008)
    for sz in (-1, 1): rbox(.03, .4, .03, sx * .72, .215, sz * .385, 'brass', bev=.008)
rbox(1.47, .03, .03, 0, .4, -.385, 'brass', bev=.008); rbox(1.47, .03, .03, 0, .4, .385, 'brass', bev=.008)
rbox(1.4, .02, .7, 0, .16, 0, 'glass', bev=.005)
node('table_3'); A(lathe('dt', [(0, .36), (.8, .36), (.82, .39), (.82, .42), (.78, .44), (0, .44)], MM('blackmarble'), seg=48))
rtor(.65, .025, 0, .44, 0, 'gold', seg=48, rseg=6, rot=(math.pi / 2, 0, 0)); rtor(.81, .02, 0, .42, 0, 'gold', seg=48, rseg=6, rot=(math.pi / 2, 0, 0))
A(lathe('db', [(.45, 0), (.5, .04), (.12, .1), (.08, .36)], MM('gold'), seg=32))
for k in range(8):
    a = k * math.pi / 4; A(ico('gem', .05, .45 * math.cos(a), .46, .45 * math.sin(a), MM('diamond'), sub=1, sy=.7))
A(ico('gemc', .12, 0, .5, 0, MM('diamond'), sub=1, sy=.8))

# ================= RUG =================
for t in range(4):
    node(f'rug_{t}'); A(box('rug', 6.2, .012, 4.4, 0, .006, 0, MM(f'rug{t}')))

# ================= CHANDELIER (hangs from roof coffer at y=11.25) =================
RF = 11.25
node('chand_0')
rcyl(.35, .35, .05, 0, RF - .025, 0, 'brass', seg=24)
for i in range(9):
    a = i * 2.4; r = .25 + .5 * (i % 3) / 2; yb = 7.4 + (i * 37 % 10) / 10 * 1.6
    x, z = r * math.cos(a), r * math.sin(a)
    rcyl(.006, .006, RF - yb, x, (RF + yb) / 2, z, 'brass', seg=6)
    rsph(.17, x, yb - .15, z, 'globe', seg=16, rings=10)
    rcyl(.05, .05, .06, x, yb + .02, z, 'brass', seg=10)
node('chand_1')  # crystal waterfall
rtor(1.1, .03, 0, 8.4, 0, 'chrome', seg=48, rseg=6, rot=(math.pi / 2, 0, 0)); rtor(.7, .025, 0, 8.4, 0, 'chrome', seg=40, rseg=6, rot=(math.pi / 2, 0, 0))
for k in range(3): rcyl(.006, .006, RF - 8.4, 1.1 * math.cos(k * 2.094), (RF + 8.4) / 2, 1.1 * math.sin(k * 2.094), 'chrome', seg=5)
for ring, (R_, n, L0) in enumerate([(1.1, 40, 1.6), (.7, 28, 2.4), (.35, 16, 3.0)]):
    for i in range(n):
        a = 2 * math.pi * i / n; L = L0 + .25 * math.sin(i * 1.7)
        rcyl(.012, .012, L, R_ * math.cos(a), 8.4 - L / 2, R_ * math.sin(a), 'crystal', seg=5)
        A(ico('drop', .045, R_ * math.cos(a), 8.4 - L - .03, R_ * math.sin(a), MM('crystal'), sub=1, sy=1.6))
rcyl(.4, .4, .05, 0, RF - .025, 0, 'chrome', seg=24)
node('chand_2')  # halo rings
rcyl(.3, .3, .05, 0, RF - .025, 0, 'darkmetal', seg=24)
for i, (R_, y, tx, tz) in enumerate([(1.6, 8.6, .12, 0), (1.15, 8.0, -.08, .1), (.7, 7.5, .05, -.12)]):
    rtor(R_, .05, 0, y, 0, 'led', seg=64, rseg=8, rot=(math.pi / 2 + tx, 0, tz))
    for k in range(3): rcyl(.004, .004, RF - y, R_ * math.cos(k * 2.094 + i), (RF + y) / 2, R_ * math.sin(k * 2.094 + i), 'darkmetal', seg=4)
node('chand_3')  # gold sunburst
rcyl(.4, .4, .06, 0, RF - .03, 0, 'gold', seg=24); rcyl(.025, .025, RF - 8.2, 0, (RF + 8.2) / 2, 0, 'gold', seg=8)
rsph(.32, 0, 8.0, 0, 'gold', seg=24, rings=16)
for i in range(46):
    u = (i + .5) / 46; th = math.acos(1 - 2 * u); ph = i * 2.39996
    d = Vector((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))); L = 1.15 + .35 * ((i * 7) % 3) / 2
    p = Vector((0, 8.0, 0)) + d * (L / 2 + .28)
    q = d.to_track_quat('Z', 'Y')
    o = cyl('ray', .012, .012, L, 0, 0, 0, MM('gold'), seg=5); o.matrix_world = Matrix.Translation(V(*p)) @ (Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Identity(4))
    # orient: build directly in blender space
    bd = V(*d).normalized(); o.matrix_world = Matrix.Translation(V(*p)) @ bd.to_track_quat('Z', 'Y').to_matrix().to_4x4(); A(o)
    tip = Vector((0, 8.0, 0)) + d * (L + .3); rsph(.05, tip.x, tip.y, tip.z, 'globe', seg=10, rings=6)

# ================= CAR SHOWPIECE (on turntable; whole car spins) =================
def wheel(x, z, r=.36, w=.26, rim='chrome', spokes=5):
    sgn = 1 if z > 0 else -1
    rtor(r - .07, .085, x, r, z, 'rubber', seg=28, rseg=10, rot=(0, 0, 0))
    rcyl(r - .1, r - .1, w * .6, x, r, z, rim, seg=24, rot=(math.pi / 2, 0, 0))
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        rbox(.05, r - .12, .03, x + math.cos(a) * (r - .12) / 2, r + math.sin(a) * (r - .12) / 2, z + sgn * w * .31, rim, bev=.01, seg=1, rot=(0, 0, a - math.pi / 2))
node('car_0__spin')  # vintage scooter
wheel(-.55, 0, .2, .1, 'chrome', 6); wheel(.62, 0, .2, .1, 'chrome', 6)
A(prism('body', [(-.85, .25), (.1, .2), (.35, .32), (.2, .52), (-.25, .62), (-.75, .7), (-.95, .55)], -.25, .25, MM('paintmint'), bev=.08, seg=4))
rbox(.6, .1, .3, -.45, .78, 0, 'blackleather', bev=.04); rcyl(.025, .025, .9, .55, .75, 0, 'chrome', seg=8, rot=(0, 0, -.35))
rbox(.08, .04, .7, .7, 1.18, 0, 'chrome', bev=.015); rsph(.09, .72, 1.08, 0, 'globe', seg=12, rings=8)
A(prism('shield', [(.38, .25), (.62, .3), (.7, 1.0), (.55, 1.05)], -.2, .2, MM('paintmint'), bev=.05, seg=3))
rbox(.25, .2, .3, .72, .45, 0, 'paintmint', bev=.08)
def car_body(paint, pts, cab, length_w=.95, wheel_rim='chrome', low=False):
    A(prism('body', pts, -length_w, length_w, MM(paint), bev=.16, seg=4))
    A(prism('cabin', cab, -length_w + .14, length_w - .14, MM('tint'), bev=.1, seg=3))
node('car_1__spin')  # classic roadster
car_body('paintred', [(-2.2, .32), (2.15, .32), (2.25, .55), (2.0, .78), (.55, .82), (-.2, .78), (-.6, .82), (-2.1, .8), (-2.3, .55)],
         [(-.15, .8), (.3, .8), (.1, 1.12), (-.05, 1.12)], .88)
rbox(.04, .3, 1.5, .28, .98, 0, 'chrome', bev=.01, rot=(0, 0, -.5))
for x in (-1.4, 1.42):
    for z in (-.86, .86): wheel(x, z, .36, .24, 'chrome', 12)
for x in (-2.3, 2.3): rbox(.08, .1, 1.7, x, .42, 0, 'chrome', bev=.04)
for z in (-.55, .55): rsph(.12, 2.18, .68, z, 'globe', seg=14, rings=8, sx=.6)
rbox(.7, .25, 1.4, -.7, .9, 0, 'blackleather', bev=.08)
for tier, paint in ((2, 'paintblue'), (3, 'gold')):
    node(f'car_{tier}__spin')  # hypercar wedge
    car_body(paint, [(-2.3, .28), (2.25, .26), (2.35, .42), (1.9, .62), (.9, .78), (-.6, .95), (-1.6, .9), (-2.3, .8), (-2.38, .5)],
             [(.95, .78), (.3, 1.18), (-.7, 1.2), (-1.35, .95)], 1.0)
    for x in (-1.45, 1.45):
        for z in (-.95, .95): wheel(x, z, .37, .3, 'darkmetal' if tier == 2 else 'gold', 7)
    rbox(.5, .05, 1.9, -2.25, 1.05, 0, 'darkmetal' if tier == 2 else 'gold', bev=.02)
    for z in (-.7, .7): rbox(.05, .25, .06, -2.1, .93, z, 'darkmetal', bev=.01)
    for z in (-.62, .62): rbox(.08, .04, .45, 2.2, .52, z, 'led', bev=.015, rot=(0, .3 if z > 0 else -.3, 0))
    rbox(.06, .04, 1.6, -2.36, .7, 0, 'led' if tier == 2 else 'onyx', bev=.015)

# ================= SCULPTURE (on plinth) =================
def plinth(m='stoneplinth', h=1.0, w=.9):
    rbox(w, h, w, 0, h / 2, 0, m, bev=.02)
node('sculpt_0'); plinth()
for i in range(5):
    rtor(.42 - i * .04, .09, 0, 1.55 + i * .05, 0, 'marble', seg=40, rseg=12, rot=(math.pi / 2 + .5 * math.sin(i * 1.3), i * .7, .4 * math.cos(i)))
rcyl(.12, .16, .2, 0, 1.1, 0, 'marble', seg=20)
node('sculpt_1'); plinth()
A(lathe('geo', [(0, 1.0), (.55, 1.02), (.68, 1.3), (.62, 1.7), (.5, 1.75), (.4, 1.55), (.3, 1.3), (0, 1.25)], MM('rock'), seg=24))
for i in range(40):
    a = random.random() * 6.283; r = random.random() * .38; h = .15 + random.random() * .3
    tilt = (r / .38) * .9
    A(cyl('cr', .05 + random.random() * .03, 0, h, r * math.cos(a), 1.3 + h / 2 + (r / .38) * .2, r * math.sin(a), MM('amethyst'), seg=6, rot=(math.sin(a) * tilt, 0, -math.cos(a) * tilt)))
node('sculpt_2'); plinth('blackmarble', 1.0, .9); rtor(.38, .03, 0, 1.02, 0, 'led', seg=40, rseg=6, rot=(math.pi / 2, 0, 0))
node('sculpt_2__bob'); rsph(.42, 0, 1.95, 0, 'gold', seg=40, rings=24)
node('sculpt_2__spin'); rtor(.68, .025, 0, 1.95, 0, 'gold', seg=64, rseg=6, rot=(math.pi / 2 + .35, 0, .2)); rtor(.8, .018, 0, 1.95, 0, 'gold', seg=64, rseg=6, rot=(math.pi / 2 - .3, .5, -.15))
node('sculpt_3'); plinth('blackmarble', 1.05, 1.0); rcyl(.42, .42, .02, 0, 1.06, 0, 'led', seg=40)
for sx in (-1, 1):
    for sz in (-1, 1): rbox(.03, 1.5, .03, sx * .48, 1.8, sz * .48, 'gold', bev=.008)
rbox(1.0, .03, 1.0, 0, 2.56, 0, 'gold', bev=.008)
node('sculpt_3__spin')
dia = [(0, 1.15)]
A(lathe('dia', [(0, 1.15), (.55, 1.75), (.58, 1.8), (.35, 2.05), (0, 2.05)], MM('diamond'), seg=8))

# ================= BAR (under the mezzanine; faces -z, bartender side +z) =================
def bottles(x0, x1, y, z, n, h=.3):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n; m = ['bottle', 'bottle2', 'bottle3'][i % 3]; hh = h * (.8 + .4 * ((i * 7) % 5) / 4)
        A(lathe('bt', [(.04, 0), (.045, .02), (.045, hh * .65), (.015, hh * .8), (.014, hh), (0, hh)], MM(m), x, y, z, seg=10))
def stools(xs, z, seat, frame, h=.78):
    for x in xs:
        A(lathe('st', [(.2, 0), (.22, .02), (.03, .05), (.03, h - .06), (.18, h - .05), (0, h - .05)], MM(frame), x, 0, z, seg=16))
        rcyl(.2, .2, .08, x, h, z, seat, seg=20); rtor(.16, .012, x, .3, z, frame, seg=20, rseg=5, rot=(math.pi / 2, 0, 0))
node('bar_0')  # brass bar cart
for sx in (-1, 1):
    for sz in (-1, 1): rcyl(.015, .015, .85, sx * .45, .47, sz * .22, 'brass', seg=8)
for y in (.25, .78): rbox(.95, .02, .5, 0, y, 0, 'glass', bev=.005, seg=1); rbox(.95, .03, .03, 0, y, -.24, 'brass', bev=.008); rbox(.95, .03, .03, 0, y, .24, 'brass', bev=.008)
for sx in (-1, 1): rtor(.07, .025, sx * .45, .08, -.22, 'rubber', seg=12, rseg=6)
rtor(.2, .012, .6, .9, 0, 'brass', seg=20, rseg=5, arc=math.pi, rot=(0, 0, -math.pi / 2))
bottles(-.38, .38, .79, -.05, 6); bottles(-.35, .35, .26, .05, 5, .26)
def counter(top, front, L=4.2, sto=None, frame='brass'):
    rbox(L, .07, .78, 0, 1.08, 0, top, bev=.02)
    rbox(L - .1, 1.0, .5, 0, .52, -.08, front, bev=.02)
    rbox(L - .1, .06, .06, 0, .06, -.34, frame, bev=.01)
node('bar_1'); counter('marble', 'walnut'); stools([-1.4, -.47, .47, 1.4], -.75, 'blackleather', 'brass')
rbox(3.8, .04, .35, 0, 1.35, 1.3, 'walnut', bev=.01); rbox(3.8, .04, .35, 0, 1.75, 1.3, 'walnut', bev=.01); rbox(3.9, .9, .06, 0, .45, 1.45, 'walnut', bev=.01)
bottles(-1.7, 1.7, 1.37, 1.3, 14); bottles(-1.7, 1.7, 1.77, 1.3, 14)
node('bar_2'); counter('blackmarble', 'onyx', 4.6, frame='gold'); stools([-1.6, -.55, .55, 1.6], -.75, 'velvetred', 'gold')
for y in (1.2, 1.6, 2.0, 2.4): rbox(4.2, .04, .32, 0, y, 1.35, 'glass', bev=.008, seg=1); rbox(4.2, .02, .04, 0, y - .03, 1.48, 'led', bev=.005)
rbox(4.4, 2.2, .06, 0, 1.5, 1.55, 'onyx', bev=.01)
for y in (1.22, 1.62, 2.02, 2.42): bottles(-1.95, 1.95, y, 1.32, 18, .28)
node('bar_3'); counter('gold', 'gold', 4.6, frame='gold'); stools([-1.6, -.55, .55, 1.6], -.75, 'blackleather', 'gold')
rbox(4.4, 2.2, .06, 0, 1.5, 1.55, 'blackmarble', bev=.01)
for y in (1.25, 1.75, 2.25): rbox(4.2, .05, .3, 0, y, 1.38, 'gold', bev=.01)
for y in (1.28, 1.78, 2.28): bottles(-1.95, 1.95, y, 1.36, 16, .3)
lv = 0
for layer, n in enumerate([4, 3, 2, 1]):
    for i in range(n):
        for k in range(n):
            x = (i - (n - 1) / 2) * .17; z = (k - (n - 1) / 2) * .17; y = 1.115 + layer * .17
            A(lathe('cp', [(.05, 0), (.012, .01), (.008, .09), (.085, .12), (.088, .16), (.0, .14)], MM('glass'), x, y, z, seg=12))
            A(lathe('ch', [(0, .12), (.078, .125), (.08, .145), (0, .145)], MM('champagne'), x, y, z, seg=12))

# ================= AQUARIUM (under mezzanine, against south glass) =================
def fishes(n, xr, yr, zr, m1='fish', m2='fish2', s=1.0):
    for i in range(n):
        x = random.uniform(*xr); y = random.uniform(*yr); z = random.uniform(*zr); m = m1 if i % 2 else m2
        rsph(.07 * s, x, y, z, m, sx=1.0, sy=.6, sz=.35, seg=10, rings=6)
        A(cyl('tail', .05 * s, 0, .08 * s, x + .09 * s, y, z, MM(m), seg=4, rot=(0, 0, math.pi / 2)))
node('aqua_0'); rbox(3.0, .9, .9, 0, .45, 0, 'walnut', bev=.02)
rbox(3.0, .03, .9, 0, .92, 0, 'blackmarble', bev=.01); rbox(2.9, .85, .8, 0, 1.36, 0, 'water', bev=.005, seg=1)
rbox(2.9, .12, .8, 0, .99, 0, 'sand', bev=.005, seg=1)
for i in range(10): rsph(.12, -1.2 + i * .27, 1.08, random.uniform(-.25, .25), ['coral', 'coral2'][i % 2], sx=.8, sy=1.3, sz=.8, seg=10, rings=8)
rbox(3.0, .08, .9, 0, 1.82, 0, 'blackmarble', bev=.01)
node('aqua_0__swim'); fishes(10, (-1.2, 1.2), (1.15, 1.65), (-.3, .3))
node('aqua_1'); rcyl(1.25, 1.25, .5, 0, .25, 0, 'blackmarble', seg=48); rcyl(1.25, 1.25, .4, 0, 4.8, 0, 'blackmarble', seg=48)
rcyl(1.15, 1.15, 4.1, 0, 2.55, 0, 'water', seg=48); rcyl(1.15, 1.15, .25, 0, .62, 0, 'sand', seg=40)
for i in range(14):
    a = random.random() * 6.283; r = random.random() * .9; rsph(.18, r * math.cos(a), .8 + random.random() * .3, r * math.sin(a), ['coral', 'coral2'][i % 2], sx=.8, sy=1.6, sz=.8, seg=10, rings=8)
rtor(1.18, .03, 0, .5, 0, 'gold', seg=48, rseg=6, rot=(math.pi / 2, 0, 0)); rtor(1.18, .03, 0, 4.6, 0, 'gold', seg=48, rseg=6, rot=(math.pi / 2, 0, 0))
node('aqua_1__swim'); fishes(26, (-.8, .8), (1.0, 4.3), (-.8, .8))
node('aqua_2'); rbox(6.4, .6, 1.7, 0, .3, 0, 'blackmarble', bev=.02); rbox(6.4, .35, 1.7, 0, 4.82, 0, 'blackmarble', bev=.02)
rbox(6.2, 4.0, 1.5, 0, 2.62, 0, 'water', bev=.005, seg=1); rbox(6.2, .3, 1.5, 0, .75, 0, 'sand', bev=.005, seg=1)
for i in range(18): rsph(.25, -2.8 + i * .33, 1.0, random.uniform(-.5, .5), ['coral', 'coral2', 'rock'][i % 3], sx=.9, sy=1.5, sz=.9, seg=10, rings=8)
node('aqua_2__swim')
for (x, y, z, s) in [(-1.3, 2.9, .15, 1.0), (1.6, 2.1, -.25, .8)]:
    rsph(.55 * s, x, y, z, 'shark', sx=1.0, sy=.32, sz=.3, seg=16, rings=10)
    A(cyl('tf', .18 * s, 0, .4 * s, x + .7 * s, y, z, MM('shark'), seg=4, rot=(0, 0, math.pi / 2)))
    A(prism('df', [(-.1, 0), (.15, 0), (.05, .28)], -.02, .02, MM('shark'), x=x, y=y + .12 * s, z=z))
    for sz in (-1, 1): A(prism('pf', [(-.15, 0), (.12, 0), (.0, -.2)], -.02, .02, MM('shark'), x=x - .1, y=y - .08, z=z + sz * .1, rot=(sz * .9, 0, 0)))
fishes(30, (-2.8, 2.8), (1.2, 4.3), (-.6, .6))

# ================= DESK (mezzanine; boss chair on +z side) =================
def office_chair(z, seat='blackleather', frame='chrome', throne=False, tm='velvetred', tf='gold'):
    if throne:
        rbox(.9, .5, .8, 0, .25, z, tf, bev=.03); rbox(.8, .16, .7, 0, .56, z - .02, tm, bev=.06, seg=4)
        rbox(.95, 1.7, .14, 0, 1.15, z + .36, tf, bev=.04); rbox(.75, 1.4, .08, 0, 1.15, z + .28, tm, bev=.05, seg=4)
        for sx in (-1, 1): rbox(.1, .3, .75, sx * .45, .75, z, tf, bev=.03)
        rsph(.09, -.47, 2.05, z + .36, tf, seg=12, rings=8); rsph(.09, .47, 2.05, z + .36, tf, seg=12, rings=8)
        return
    for k in range(5):
        a = 2 * math.pi * k / 5; rbox(.05, .04, .34, math.cos(a) * .17, .07, z + math.sin(a) * .17, frame, bev=.01, rot=(0, -a + math.pi / 2, 0))
    rcyl(.03, .03, .4, 0, .3, z, frame, seg=10); rbox(.58, .1, .55, 0, .52, z, seat, bev=.04)
    rbox(.56, .75, .1, 0, 1.0, z + .3, seat, bev=.05, rot=(.12, 0, 0))
node('desk_0'); rbox(2.2, .06, 1.0, 0, .75, 0, 'oak', bev=.02)
for sx in (-1, 1): rbox(.06, .72, .9, sx * 1.04, .36, 0, 'oak', bev=.01)
rbox(2.0, .5, .04, 0, .45, -.42, 'oak', bev=.01); office_chair(.85)
rbox(.5, .025, .34, .3, .79, .02, 'darkmetal', bev=.005); rbox(.44, .004, .2, .3, .804, .06, 'keysblack', bev=.001, seg=1)
lc = (.3, .79 + .16 * math.cos(.3), -.15 - .16 * math.sin(.3))
rbox(.5, .32, .015, lc[0], lc[1], lc[2], 'darkmetal', bev=.004, rot=(-.3, 0, 0))
rbox(.46, .28, .003, lc[0], lc[1] + .011 * math.sin(.3), lc[2] + .011 * math.cos(.3), 'screen', bev=.0005, seg=1, rot=(-.3, 0, 0))
node('desk_1'); rbox(2.4, .03, 1.0, 0, .76, 0, 'glass', bev=.006, seg=1)
for sx in (-1, 1): rbox(.06, .74, .06, sx * 1.0, .37, 0, 'chrome', bev=.01); rbox(.06, .06, .9, sx * 1.0, .03, 0, 'chrome', bev=.01)
for x in (-.62, 0, .62):
    ry = -x * .8; mz = .22 + abs(x) * .3; nx, nz = math.sin(ry), math.cos(ry)
    rbox(.6, .36, .03, x, 1.12, mz, 'darkmetal', bev=.008, rot=(0, ry, 0))
    rbox(.56, .32, .004, x + nx * .018, 1.12, mz + nz * .018, 'screen', bev=.0005, seg=1, rot=(0, ry, 0))
    rcyl(.015, .015, .3, x - nx * .03, .92, mz - nz * .03, 'chrome', seg=8)
    rbox(.22, .012, .16, x - nx * .03, .782, mz - nz * .03, 'chrome', bev=.004, rot=(0, ry, 0))
office_chair(.95, 'blackleather', 'chrome')
node('desk_2'); rbox(2.7, .8, 1.0, 0, .4, 0, 'marble', bev=.02); rbox(2.74, .04, 1.04, 0, .82, 0, 'gold', bev=.01)
office_chair(1.0, throne=True)
rbox(.6, .03, .4, .5, .855, 0, 'blackleather', bev=.008); A(lathe('lamp', [(.1, 0), (.1, .02), (.015, .04), (.015, .4), (.15, .42), (.08, .55), (0, .55)], MM('gold'), -.9, .84, .1, seg=16))
node('desk_3'); rbox(2.7, .8, 1.0, 0, .4, 0, 'gold', bev=.03)
for sx in (-1, 1): rbox(.08, .78, 1.0, sx * 1.37, .39, 0, 'gold', bev=.02)
rbox(2.3, .6, .02, 0, .4, -.51, 'blackmarble', bev=.004)
office_chair(1.0, throne=True, tm='blackleather', tf='gold')
A(lathe('globe', [(.14, 0), (.14, .03), (.02, .05), (.02, .25), (0, .25)], MM('gold'), -.9, .8, .1, seg=16)); rsph(.16, -.9, 1.22, .1, 'gold', seg=20, rings=12)

# ================= PIANO (mezzanine) =================
PIANO = [(-.75, 0), (.75, 0), (.75, .55), (.62, 1.05), (.35, 1.45), (.15, 1.75), (-.05, 1.92), (-.35, 1.95), (-.6, 1.85), (-.73, 1.6), (-.75, 1.2)]
def piano(body, legm, keys=True):
    pts = [(x, z) for x, z in PIANO]
    o = prism('pb', [(x, -z) for x, z in pts], 0, 1, MM(body), bev=.02, seg=2)
    # prism extrudes along z: rebuild as horizontal by rotating: outline in game XZ, height along Y
    bpy.data.objects.remove(o)
    bm = bmesh.new(); a = [bm.verts.new(V(x, .62, z)) for x, z in pts]; b = [bm.verts.new(V(x, .98, z)) for x, z in pts]; n = len(pts)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(a[::-1]); bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.02, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    A(mkobj('pbody', bm, MM(body)))
    bm = bmesh.new(); a = [bm.verts.new(V(x, 0, z)) for x, z in pts]; b = [bm.verts.new(V(x, .025, z)) for x, z in pts]
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(a[::-1]); bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lid = mkobj('lid', bm, MM(body)); lid.matrix_world = Matrix.Translation(V(.75, .99, 0)) @ Matrix.Rotation(.62, 4, V(0, 0, 1).normalized()) @ Matrix.Translation(V(-.75, 0, 0)); A(lid)
    rcyl(.012, .012, .62, .2, 1.27, .9, 'chrome', seg=6, rot=(0, 0, .35))
    for (x, z) in [(-.62, .12), (.62, .12), (-.2, 1.7)]:
        A(lathe('pl', [(.07, 0), (.05, .08), (.06, .55), (.09, .62)], MM(legm), x, 0, z, seg=14))
    rbox(1.5, .1, .3, 0, .76, -.12, body, bev=.02)
    rbox(1.4, .03, .18, 0, .825, -.17, 'keys', bev=.004, seg=1)
    for k in range(36):
        if k % 7 in (2, 6): continue
        rbox(.014, .02, .1, -.68 + k * .039, .848, -.13, 'keysblack', bev=.002, seg=1)
    rbox(1.3, .22, .02, 0, 1.0, -.02, body, bev=.005, rot=(.25, 0, 0))
    rbox(.9, .1, .38, 0, .5, -.75, body, bev=.03); rbox(.85, .06, .33, 0, .57, -.75, 'blackleather', bev=.02)
    for sx in (-1, 1):
        for sz in (-1, 1): rcyl(.025, .02, .45, sx * .38, .225, -.75 + sz * .14, legm, seg=8)
node('piano_0'); piano('lacquer', 'lacquer')
node('piano_1'); piano('whitelacquer', 'gold')
node('piano_2'); piano('crystal', 'gold')

# ================= TELESCOPE (mezzanine, looks north over the balustrade) =================
def tripod(m, h=1.2, foot=.5):
    for k in range(3):
        a = 2 * math.pi * k / 3 + .3; fx, fz = math.cos(a) * foot, math.sin(a) * foot
        mid = Vector((fx / 2, h / 2, fz / 2)); L = math.sqrt(foot * foot + h * h)
        o = cyl('leg', .02, .02, L, 0, 0, 0, MM(m), seg=8); d = V(-fx, h, -fz).normalized()
        o.matrix_world = Matrix.Translation(V(*mid)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); A(o)
def scope(m, L=1.4, r=.08, y=1.3, ang=.45, cap='brass'):
    d = Vector((0, math.sin(ang), -math.cos(ang))); c = Vector((0, y, 0))
    for (rr, l0, l1, mm) in [(r, -.45, L - .45, m), (r * 1.25, L - .55, L - .4, cap), (r * .6, -.65, -.4, m)]:
        o = cyl('tube', rr, rr * (1.0 if rr != r else .92), l1 - l0, 0, 0, 0, MM(mm), seg=20)
        p = c + d * ((l0 + l1) / 2); o.matrix_world = Matrix.Translation(V(*p)) @ V(*d).to_track_quat('Z', 'Y').to_matrix().to_4x4(); A(o)
node('scope_0'); tripod('wood'); rbox(.12, .1, .12, 0, 1.22, 0, 'brass', bev=.02); scope('brass')
node('scope_1'); rcyl(.25, .3, .1, 0, .05, 0, 'darkmetal', seg=24); rcyl(.09, .11, 1.1, 0, .6, 0, 'darkmetal', seg=20); rbox(.2, .2, .25, 0, 1.25, 0, 'darkmetal', bev=.03)
scope('white', 2.0, .13, 1.4, .5, 'darkmetal')
node('scope_2'); tripod('gold', 1.25, .55); rsph(.09, 0, 1.28, 0, 'gold', seg=14, rings=10); scope('gold', 1.7, .1, 1.38, .5, 'blackmarble')

# ================= join per node + export =================
out = []
for n, objs in items.items():
    if not objs: continue
    o = join(objs, n)
    me = o.data
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(38))
    except Exception as e: print('sharp', e)
    out.append(o)
print('items', len(out), 'verts', sum(len(o.data.vertices) for o in out), flush=True)
if os.environ.get('PREVIEW'):
    sys.exit(0)
select_only(out)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/decor.glb', export_format='GLB', use_selection=True, export_texcoords=False, export_normals=True,
                          export_materials='EXPORT', export_yup=True, export_apply=True)
print('done', flush=True)
