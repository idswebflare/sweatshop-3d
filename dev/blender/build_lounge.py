"""Penthouse: 32x24 m double-height glass box, central bronze lift core wrapped by a floating spiral stair
that climbs 270 deg to a glass bridge and a south mezzanine. Bakes day/night irradiance:
  'lfloor' lower floor (planar), 'mfloor' mezzanine floor (planar), 'lroom' everything else (smart UV)."""
import sys, math, time, os, random
sys.path.insert(0, '/home/claude/blend')
import bpy, bmesh
from mathutils import Vector
from blib import *

SAMPLES = int(os.environ.get('SAMPLES', '48'))
RES = int(os.environ.get('RES', '2048'))
OUT = '/home/claude/blend/out'
sc = reset()
sc.cycles.samples = SAMPLES
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 0; sc.cycles.transmission_bounces = 0
sc.cycles.use_light_tree = True
sc.render.bake.margin = 6

LW, LD = 16, 12          # half width (x), half depth (z)
H = 5.4                  # mezzanine floor level
TOP = 10.8               # roof underside
MZ = 5.0                 # mezzanine front edge (z), runs to +LD
RC = 1.3                 # lift core radius
RI, RO = 1.36, 2.9       # stair inner/outer radius
PH0, SW = 135.0, 270.0   # stair start angle (deg, atan2(z,x)), sweep
NST = 32
BW = 1.1                 # bridge half width
CV = (-12.5, -10.0, 12.5, 3.2)  # roof coffer (x0,z0,x1,z1)
CH2 = TOP + .45
G = 0.55
def M_(n, c, **k): return mat(n, c, **k)
M = {}
for n, c in [('stone', (.6, .6, .6)), ('oak', (.55, .4, .27)), ('lceil', (.82, .81, .79)), ('trim', (.06, .06, .065)), ('bronze', (.42, .3, .18)),
             ('brass', (.7, .52, .25)), ('marble', (.86, .85, .83)), ('steel', (.55, .56, .58)), ('plant', (.22, .42, .18)), ('pot', (.32, .31, .3)),
             ('soil', (.1, .08, .06)), ('bark', (.25, .2, .15)), ('lwall', (.78, .76, .72)), ('slat', (.42, .27, .15)), ('cabwall', (G, G, G)),
             ('cabfloor', (.35, .35, .35)), ('cabceil', (.7, .7, .7)), ('dark', (.08, .08, .09)), ('light', (.85, .85, .85)), ('led', (1, 1, 1)), ('down', (1, 1, 1))]:
    M[n] = M_(n, c)

room = []
def R(o): room.append(o); return o

def mk(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if isinstance(m, list):
        for mm in m: me.materials.append(mm)
    else: me.materials.append(m)
    return o

def vq(name, pts, nrm, m):
    bm = bmesh.new(); vs = [bm.verts.new(V(*p)) for p in pts]; f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.dot(V(*nrm)) < 0: f.normal_flip()
    return mk(name, bm, m)

def hquad(name, x0, z0, x1, z1, y, up, m, step=3.0):
    bm = bmesh.new(); nx = max(1, round((x1 - x0) / step)); nz = max(1, round((z1 - z0) / step)); vv = {}
    for i in range(nx + 1):
        for k in range(nz + 1):
            vv[i, k] = bm.verts.new(V(x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * k / nz))
    for i in range(nx):
        for k in range(nz):
            bm.faces.new((vv[i, k], vv[i + 1, k], vv[i + 1, k + 1], vv[i, k + 1]))
    bm.normal_update()
    for f in bm.faces:
        if (f.normal.z > 0) != up: f.normal_flip()
    return mk(name, bm, m)

def sector(name, r0, r1, a0, a1, y0, y1, m, seg=None):
    """solid annular sector between angles a0..a1 (deg, game atan2(z,x)), from y0 to y1"""
    seg = seg or max(2, int(abs(a1 - a0) / 6))
    bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * i / seg); c, s = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(V(r * c, y, r * s)) for (r, y) in [(r0, y0), (r1, y0), (r1, y1), (r0, y1)]])
    for i in range(seg):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mk(name, bm, m)

def helix_tube(name, r, a0, a1, y0, y1, rad, m, seg=96, rseg=8):
    bm = bmesh.new(); rings = []
    pts = []
    for i in range(seg + 1):
        t = i / seg; a = math.radians(a0 + (a1 - a0) * t)
        pts.append(Vector((r * math.cos(a), y0 + (y1 - y0) * t, r * math.sin(a))))
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, seg)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0, 1, 0)); n1 = tg.cross(up).normalized(); n2 = n1.cross(tg).normalized()
        rings.append([bm.verts.new(V(*(p + (n1 * math.cos(2 * math.pi * k / rseg) + n2 * math.sin(2 * math.pi * k / rseg)) * rad))) for k in range(rseg)])
    for i in range(seg):
        a, b = rings[i], rings[i + 1]
        for k in range(rseg):
            bm.faces.new((a[k], a[(k + 1) % rseg], b[(k + 1) % rseg], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mk(name, bm, m)

def helix_ribbon(name, r, a0, a1, y0, y1, hgt, m, seg=96, inward=False):
    """vertical ribbon following the helix (stringer / glass panel), from y(t) - 0 to y(t)+hgt"""
    bm = bmesh.new(); col = []
    for i in range(seg + 1):
        t = i / seg; a = math.radians(a0 + (a1 - a0) * t); y = y0 + (y1 - y0) * t
        col.append((bm.verts.new(V(r * math.cos(a), y, r * math.sin(a))), bm.verts.new(V(r * math.cos(a), y + hgt, r * math.sin(a)))))
    for i in range(seg):
        bm.faces.new((col[i][0], col[i + 1][0], col[i + 1][1], col[i][1]))
    bm.normal_update()
    return mk(name, bm, m)

# =============== floors (own lightmaps) ===============
def planar_floor(name, x0, z0, x1, z1, y, m, tile):
    bm = bmesh.new(); uv0 = bm.loops.layers.uv.new('tile'); uvl = bm.loops.layers.uv.new('lm')
    f = bm.faces.new([bm.verts.new(V(x, y, z)) for x, z in [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]])
    for lp in f.loops:
        co = lp.vert.co; gx, gz = co.x, -co.y
        lp[uv0].uv = (gx / tile, gz / tile)
        lp[uvl].uv = ((gx - x0) / (x1 - x0), 1 - (gz - z0) / (z1 - z0))
    o = mk(name, bm, m)
    for p in o.data.polygons:
        if p.normal.z < 0: p.flip()
    return o
floorL = planar_floor('lfloor', -LW, -LD, LW, LD, 0, M['stone'], 1.6)
floorM = planar_floor('mfloor', -LW, MZ, LW, LD, H, M['oak'], 1.0)

# =============== roof with coffer + perimeter cove ===============
x0, z0, x1, z1 = CV
for (a, b, c, d) in [(-LW, -LD, LW, z0), (-LW, z1, LW, LD), (-LW, z0, x0, z1), (x1, z0, LW, z1)]:
    R(hquad('roofR', a, b, c, d, TOP, False, M['lceil'], 4))
R(hquad('roofC', x0, z0, x1, z1, CH2, False, M['lceil'], 4))
for (p, nrm) in [([(x0, TOP, z0), (x1, TOP, z0), (x1, CH2, z0), (x0, CH2, z0)], (0, 0, 1)), ([(x0, TOP, z1), (x1, TOP, z1), (x1, CH2, z1), (x0, CH2, z1)], (0, 0, -1)),
                 ([(x0, TOP, z0), (x0, TOP, z1), (x0, CH2, z1), (x0, CH2, z0)], (1, 0, 0)), ([(x1, TOP, z0), (x1, TOP, z1), (x1, CH2, z1), (x1, CH2, z0)], (-1, 0, 0))]:
    R(vq('cove', p, nrm, M['lceil']))
for (cx, cz, w, d) in [((x0 + x1) / 2, z0 - .15, x1 - x0 + .6, .3), ((x0 + x1) / 2, z1 + .15, x1 - x0 + .6, .3), (x0 - .15, (z0 + z1) / 2, .3, z1 - z0), (x1 + .15, (z0 + z1) / 2, .3, z1 - z0)]:
    R(box('lip', w, .08, d, cx, TOP - .04, cz, M['lceil']))
leds = []
for (cx, cz, w, d) in [((x0 + x1) / 2, z0 + .06, x1 - x0, .05), ((x0 + x1) / 2, z1 - .06, x1 - x0, .05), (x0 + .06, (z0 + z1) / 2, .05, z1 - z0), (x1 - .06, (z0 + z1) / 2, .05, z1 - z0)]:
    leds.append(box('ledC', w, .02, d, cx, CH2 - .02, cz, M['led']))

# =============== glass walls: black frames (glass added in game) ===============
for zz in (-LD, LD):
    R(box('sill', 2 * LW, .1, .18, 0, .05, zz, M['trim'])); R(box('head', 2 * LW, .14, .18, 0, TOP - .07, zz, M['trim']))
    R(box('trn', 2 * LW, .08, .14, 0, H + .2, zz, M['trim']))
    for i in range(9):
        R(box('mul', .08, TOP, .14, -LW + i * 4, TOP / 2, zz, M['trim']))
for xx in (-LW, LW):
    R(box('sillX', .18, .1, 2 * LD, xx, .05, 0, M['trim'])); R(box('headX', .18, .14, 2 * LD, xx, TOP - .07, 0, M['trim']))
    R(box('trnX', .14, .08, 2 * LD, xx, H + .2, 0, M['trim']))
    for k in range(7):
        R(box('mulX', .14, TOP, .08, xx, TOP / 2, -LD + k * 4, M['trim']))
for (xx, zz) in [(-LW, -LD), (LW, -LD), (-LW, LD), (LW, LD)]:
    R(box('col', .5, TOP, .5, xx - math.copysign(.2, xx), TOP / 2, zz - math.copysign(.2, zz), M['trim'], bev=.01))

# =============== mezzanine slab, fascia, structure ===============
R(hquad('mzU', -LW, MZ, LW, LD, H - .38, False, M['lceil'], 4))           # underside
R(box('mzF', 2 * LW, .38, .06, 0, H - .19, MZ - .03, M['lceil']))           # front fascia
R(box('mzFb', 2 * LW, .06, .1, 0, H - .03, MZ - .05, M['brass']))           # brass nosing
for xx in (-11, -5.5, 5.5, 11):
    R(cyl('mzCol', .16, .16, H - .38, xx, (H - .38) / 2, MZ + .5, M['bronze'], seg=24))
# balustrade frame (glass panes in game): brass top rail + base shoe
for (a, b) in [(-LW + .3, -BW), (BW, LW - .3)]:
    R(box('rail', b - a, .05, .07, (a + b) / 2, H + 1.08, MZ + .06, M['brass'], bev=.015))
    R(box('shoe', b - a, .1, .1, (a + b) / 2, H + .05, MZ + .06, M['trim']))
# bridge: deck + rails
R(box('brD', 2 * BW, .3, MZ - 1.0, 0, H - .15, (MZ + 1.0) / 2, M['marble']))
for sx in (-1, 1):
    zs = 2.72 if sx > 0 else 0.62
    R(box('brR', .07, .05, MZ - zs, sx * (BW - .04), H + 1.08, (MZ + zs) / 2, M['brass'], bev=.015))
    R(box('brS', .1, .1, MZ - zs, sx * (BW - .05), H + .05, (MZ + zs) / 2, M['trim']))
# landing (top of stairs, joins the bridge)
R(sector('land', RC, RO + .05, 44.9, 90, H - .3, H - .002, M['marble'], seg=10))

# =============== lift core ===============
bm = bmesh.new(); SEG, NY = 64, 12
rows = []
ys = [0, .6, 1.2, 1.8, 2.3, 2.75] + [2.75 + (TOP - 2.75) * k / 6 for k in range(1, 7)]
for y in ys:
    rows.append([bm.verts.new(V(RC * math.cos(2 * math.pi * i / SEG), y, RC * math.sin(2 * math.pi * i / SEG))) for i in range(SEG)])
for j in range(len(ys) - 1):
    for i in range(SEG):
        a = 2 * math.pi * (i + .5) / SEG; cx, cz = math.cos(a) * RC, math.sin(a) * RC
        if ys[j] < 2.74 and abs(cx) < .95 and cz < 0: continue   # doorway portal cut-out
        bm.faces.new((rows[j][i], rows[j][(i + 1) % SEG], rows[j + 1][(i + 1) % SEG], rows[j + 1][i]))
bm.normal_update()
for f in bm.faces:
    c = f.calc_center_median();
    if f.normal.dot(Vector((c.x, c.y, 0))) < 0: f.normal_flip()
R(mk('core', bm, M['bronze']))
# vertical brass fins on the core
for i in range(24):
    a = 2 * math.pi * (i + .5) / 24; cx, cz = math.cos(a) * (RC + .03), math.sin(a) * (RC + .03)
    y0 = 2.9 if (abs(cx) < 1.15 and cz < 0) else 0
    R(box('fin', .04, TOP - y0, .04, cx, (TOP + y0) / 2, cz, M['brass'], rot=(0, -a, 0)))
# portal: flat bronze frame around the door on the north face
PZ = -math.sqrt(RC * RC - .95 * .95)
R(box('ptL', .3, 2.75, .14, -.88, 1.375, PZ - .02, M['brass'], bev=.01)); R(box('ptR', .3, 2.75, .14, .88, 1.375, PZ - .02, M['brass'], bev=.01))
R(box('ptH', 2.06, .45, .14, 0, 2.525, PZ - .02, M['brass'], bev=.01))
R(box('ind', .5, .24, .02, 0, 2.5, PZ - .1, M['dark']))
# vestibule between portal and cab
for sx in (-1, 1):
    R(vq('vest', [(sx * .75, 0, PZ), (sx * .75, 0, -.8), (sx * .75, 2.3, -.8), (sx * .75, 2.3, PZ)], (-sx, 0, 0), M['bronze']))
R(vq('vestT', [(-.75, 2.3, PZ), (.75, 2.3, PZ), (.75, 2.3, -.8), (-.75, 2.3, -.8)], (0, -1, 0), M['bronze']))
R(vq('vestF', [(-.75, .002, PZ), (.75, .002, PZ), (.75, .002, -.8), (-.75, .002, -.8)], (0, 1, 0), M['cabfloor']))
# cab: interior x -.75..75, z -.8..+.8, door on -z
CW, CDp, CHc = .75, .8, 2.55
R(vq('cabF', [(-CW, .002, -CDp), (CW, .002, -CDp), (CW, .002, CDp), (-CW, .002, CDp)], (0, 1, 0), M['cabfloor']))
R(vq('cabC', [(-CW, CHc, -CDp), (CW, CHc, -CDp), (CW, CHc, CDp), (-CW, CHc, CDp)], (0, -1, 0), M['cabceil']))
R(vq('cabB', [(-CW, 0, CDp), (CW, 0, CDp), (CW, CHc, CDp), (-CW, CHc, CDp)], (0, 0, -1), M['cabwall']))
R(vq('cabS1', [(-CW, 0, -CDp), (-CW, 0, CDp), (-CW, CHc, CDp), (-CW, CHc, -CDp)], (1, 0, 0), M['cabwall']))
R(vq('cabS2', [(CW, 0, -CDp), (CW, 0, CDp), (CW, CHc, CDp), (CW, CHc, -CDp)], (-1, 0, 0), M['cabwall']))
R(vq('cabFr', [(-CW, 2.3, -CDp), (CW, 2.3, -CDp), (CW, CHc, -CDp), (-CW, CHc, -CDp)], (0, 0, 1), M['cabwall']))
R(cyl('rail', .02, .02, 1.3, 0, .95, CDp - .06, M['steel'], seg=10, rot=(0, 0, math.pi / 2)))
R(box('cabPanel', .02, .5, .22, CW - .012, 1.25, -.35, M['dark']))
for k in range(5):
    R(cyl('cbtn', .018, .018, .012, CW - .025, 1.05 + k * .09, -.35, M['light'], seg=10, rot=(0, 0, math.pi / 2)))
cabL = box('cabLight', .5, .02, .8, 0, CHc - .011, 0, M['led'])

# =============== spiral stair ===============
rise = H / NST; da = SW / NST
for i in range(NST):
    a0 = PH0 + i * da; y = (i + 1) * rise
    R(sector('tread', RI, RO, a0 + .3, a0 + da - .3, y - .07, y, M['marble'], seg=3))
    leds.append(sector('tled', RO - .06, RO - .02, a0 + 1, a0 + da - 1, y - .075, y - .07, M['led'], seg=2))
R(helix_ribbon('stringer', RO + .01, PH0, PH0 + SW, -.35, H - .35, .32, M['bronze']))
R(helix_ribbon('stringerI', RI - .01, PH0, PH0 + SW, -.35, H - .35, .32, M['bronze']))
R(helix_tube('hrail', RO + .02, PH0 + 2, PH0 + SW + 2, 1.02, H + 1.06, .03, M['brass']))
R(helix_tube('hrailI', RC + .06, PH0 + 2, PH0 + SW, .92, H + .92, .025, M['brass']))
R(helix_ribbon('gshoe', RO + .02, PH0, PH0 + SW, 0, H, .06, M['trim']))
# landing outer rail (from stair top round to the bridge)
R(helix_tube('lrail', RO + .02, 47, 68, H + 1.06, H + 1.06, .03, M['brass'], seg=8))
R(helix_ribbon('lshoe', RO + .02, 45, 68, H - .01, H - .01, .06, M['trim'], seg=8))

# =============== plants (built in) ===============
random.seed(11)
def olive(x, z, s, y=0):
    R(cyl('pot', .45 * s, .36 * s, .66 * s, x, y + .33 * s, z, M['pot'], seg=24))
    R(cyl('soil', .42 * s, .42 * s, .02, x, y + .65 * s, z, M['soil'], seg=20))
    R(cyl('trunk', .05 * s, .08 * s, 1.1 * s, x, y + 1.15 * s, z, M['bark'], seg=8))
    for k in range(3):
        a = k * 2.1 + random.random()
        R(cyl('br', .025 * s, .04 * s, .7 * s, x + math.cos(a) * .17 * s, y + 1.85 * s, z + math.sin(a) * .17 * s, M['bark'], seg=6, rot=(math.sin(a) * .5, 0, -math.cos(a) * .5)))
    for k in range(30):
        a = random.random() * 6.283; r = random.random() ** .5 * .8 * s; h = y + 2.0 * s + random.uniform(-.4, .5) * s
        R(sph('leafc', random.uniform(.15, .26) * s, x + math.cos(a) * r, h, z + math.sin(a) * r, M['plant'], sx=1.2, sy=.7, sz=1.0, seg=8, rings=5))
for (x, z, s) in [(-15, -11, 1.3), (15, -11, 1.3), (-15, 4.2, 1.1), (15, 4.2, 1.1), (-15, 11, 1.1), (15, 11, 1.1)]:
    olive(x, z, s)
for (x, z, s) in [(-15, 11.1, 1.0), (15, 11.1, 1.0), (-3.2, 11.2, .8), (3.2, 11.2, .8)]:
    olive(x, z, s, H)

roomO = join(room, 'lroom')
smart_uv(roomO, 'lm', margin=0.0025)
ledO = join(leds + [cabL], 'lleds')
print('lounge verts', len(roomO.data.vertices), 'faces', len(roomO.data.polygons), flush=True)

# occluders: roof, slab below, mezz slab body
occ = [box('roof', 2 * LW + 2, .3, 2 * LD + 2, 0, CH2 + .2, 0, M['lwall']), box('slab', 160, .2, 160, 0, -.3, 0, mat('ground', (.16, .16, .17))),
       box('mzBody', 2 * LW, .3, LD - MZ, 0, H - .22, (LD + MZ) / 2, M['lceil'])]

DLs = [(x, z) for x in range(-14, 15, 4) for z in (-10, -6, -2, 2) if not (x0 < x < x1 and z0 < z < z1)] + [(x, z) for x in (-14, -10, -6, 6, 10, 14) for z in (-6, -2, 2)]
DLs = [(x, -10.6) for x in range(-14, 15, 4)] + [(x, 2.8) for x in range(-14, 15, 4)] + [(-15, z) for z in (-7, -3, 1)] + [(15, z) for z in (-7, -3, 1)]
DLm = [(x, z) for x in range(-14, 15, 4) for z in (7, 10.4)]
DLu = [(x, z) for x in range(-14, 15, 4) for z in (7.4, 10.4)]

def spot(x, y, z, e, ang=100):
    L = bpy.data.lights.new('S', 'SPOT'); L.energy = e; L.spot_size = math.radians(ang); L.spot_blend = .7; L.color = (1, .85, .66); L.shadow_soft_size = .05
    o = bpy.data.objects.new('S', L); sc.collection.objects.link(o); o.location = V(x, y, z)

def setup(day):
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    k = .45 if day else 1.0
    for (x, z) in DLs: spot(x, TOP - .03, z, 160 * k, 80)
    for (x, z) in DLm: spot(x, H - .42, z, 70 * k)
    for (x, z) in DLu: spot(x, TOP - .03, z, 120 * k, 80)
    xa, za, xb, zb = CV
    for (cx, cz, w, d) in [((xa + xb) / 2, za + .12, xb - xa, .1), ((xa + xb) / 2, zb - .12, xb - xa, .1), (xa + .12, (za + zb) / 2, .1, zb - za), (xb - .12, (za + zb) / 2, .1, zb - za)]:
        a = area_light('Led', w, d, cx, CH2 - .06, cz, 110 * k * max(w, d) / 15, (1, .8, .58))
        a.rotation_euler = (math.pi, 0, 0)
    # stair tread glow
    for i in range(0, NST, 2):
        a = math.radians(PH0 + (i + .5) * da); r = RO - .2
        L = bpy.data.lights.new('T', 'POINT'); L.energy = 6 * k; L.color = (1, .82, .6); L.shadow_soft_size = .1
        o = bpy.data.objects.new('T', L); sc.collection.objects.link(o); o.location = V(r * math.cos(a), (i + 1) * rise - .2, r * math.sin(a))
    area_light('Acab', .45, .75, 0, 2.52, 0, 22)
    if day:
        sun_light('Sun', (-8, -14, 20), float(os.environ.get('SUNS', '4.0')), 0.8)
        world((0.55, 0.72, 1.0), float(os.environ.get('SKYS', '1.0')))
    else:
        world((0.05, 0.07, 0.14), 0.25)

if os.environ.get('PREVIEW'):
    setup(int(os.environ.get('DAY','1')))
    sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.cycles.samples = int(os.environ.get('PS','24'))
    sc.view_settings.view_transform = 'AgX'
    for o in leds_obj if False else []: pass
    camd = bpy.data.cameras.new('c'); camd.lens = 16; cam = bpy.data.objects.new('c', camd); sc.collection.objects.link(cam); sc.camera = cam
    for i, (pos, tgt) in enumerate([((0, 1.6, -3.2), (0, 2.6, -12)), ((-2, 1.6, -9), (0, 4, 4)), ((8, 7, -9), (-2, 3, 4)), ((-6, H + 1.6, 9), (6, 3, -6)), ((3, 1.6, 8), (0, 4, -4))]):
        cam.location = V(*pos); d = V(*tgt) - V(*pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'/home/claude/blend/out/lpv_{i}.jpg'; sc.render.image_settings.file_format = 'JPEG'; bpy.ops.render.render(write_still=True)
    sys.exit(0)
def bake_pair(objs, name, w, h):
    for day in (1, 0):
        setup(day)
        img = bpy.data.images.new(name + ('_d' if day else '_n'), w, h, float_buffer=True)
        t = time.time(); bake_into(objs, img); print(name, 'day' if day else 'night', 'baked in', round(time.time() - t, 1), 's', flush=True)
        save_float(img, f'{OUT}/{name}_{"d" if day else "n"}.exr')
if not os.environ.get('SKIPF'):
    bake_pair([floorL], 'lfloor', RES * 3 // 4, RES * 9 // 16)
    bake_pair([floorM], 'mfloor', RES * 3 // 4, RES * 3 // 16)
bake_pair([roomO], 'lroom', RES, RES)

for o in bpy.data.objects:
    if o.type == 'LIGHT': bpy.data.objects.remove(o)
for m in bpy.data.materials:
    n = m.node_tree.nodes.get('BAKE')
    if n: m.node_tree.nodes.remove(n)
for o in occ: bpy.data.objects.remove(o)
for f in (floorL, floorM): f.data.uv_layers.active = f.data.uv_layers['tile']
select_only([floorL, floorM, roomO, ledO])
bpy.ops.export_scene.gltf(filepath=f'{OUT}/lounge.glb', export_format='GLB', use_selection=True, export_texcoords=True, export_normals=True,
                          export_materials='EXPORT', export_yup=True, export_apply=True)
print('done', flush=True)
