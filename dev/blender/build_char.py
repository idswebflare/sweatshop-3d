import sys, math, os
sys.path.insert(0, '/home/claude/blend')
import bpy, bmesh
from mathutils import Vector
from blib import *

OUT = '/home/claude/blend/out'
sc = reset()
# palette regions (UV.x = (idx+.5)/16)
REG = dict(skin=0, shirt=1, pants=2, shoes=3, hair=4, eye=5, white=6, lips=7, sleeve=8, belt=9, acc=10, tie=11, badge=12, strap=13)
BONES = {  # name: (head, tail, parent) game coords
    'hips': ((0, .95, 0), (0, .80, 0), None),
    'spine': ((0, .99, 0), (0, 1.52, 0), 'hips'),
    'head': ((0, 1.59, 0), (0, 1.86, 0), 'spine'),
    'shR': ((-.215, 1.46, 0), (-.215, 1.18, 0), 'spine'), 'elR': ((-.215, 1.18, 0), (-.215, .90, 0), 'shR'), 'haR': ((-.215, .90, 0), (-.215, .80, 0), 'elR'),
    'shL': ((.215, 1.46, 0), (.215, 1.18, 0), 'spine'), 'elL': ((.215, 1.18, 0), (.215, .90, 0), 'shL'), 'haL': ((.215, .90, 0), (.215, .80, 0), 'elL'),
    'hpR': ((-.1, .89, 0), (-.1, .47, 0), 'hips'), 'knR': ((-.1, .47, 0), (-.1, .05, 0), 'hpR'),
    'hpL': ((.1, .89, 0), (.1, .47, 0), 'hips'), 'knL': ((.1, .47, 0), (.1, .05, 0), 'hpL'),
}
arm_d = bpy.data.armatures.new('rig'); rig = bpy.data.objects.new('rig', arm_d); sc.collection.objects.link(rig)
select_only([rig]); bpy.ops.object.mode_set(mode='EDIT')
eb = {}
for n, (h, t, p) in BONES.items():
    b = arm_d.edit_bones.new(n); b.head = V(*h); b.tail = V(*t); eb[n] = b
for n, (h, t, p) in BONES.items():
    if p: eb[n].parent = eb[p]
bpy.ops.object.mode_set(mode='OBJECT')

def skin_chain(name, pts, radii, edges=None, sub=1):
    """pts game coords; builds skin-modifier tube mesh and returns evaluated mesh object"""
    me = bpy.data.meshes.new(name)
    vs = [V(*p) for p in pts]
    if edges is None: edges = [(i, i + 1) for i in range(len(pts) - 1)]
    me.from_pydata(vs, edges, [])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.modifiers.new('skin', 'SKIN')
    sv = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        rr = r if isinstance(r, tuple) else (r, r)
        sv[i].radius = rr
    sv[0].use_root = True
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    m2 = bpy.data.meshes.new_from_object(ev)
    o2 = bpy.data.objects.new(name, m2); sc.collection.objects.link(o2)
    bpy.data.objects.remove(o)
    return o2

def bm_obj(name, build):
    bm = bmesh.new(); build(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

parts = []  # (obj, weight_fn(game_xyz)->{bone:w}, region_fn(game_xyz)->idx)
def gxyz(co): return (co.x, co.z, -co.y)
def blend(a, b, t): t = max(0, min(1, t)); return {a: 1 - t, b: t} if a != b else {a: 1}

# torso (with shoulder branches and neck)
tor = skin_chain('torso', [(0, .9, 0), (0, .98, 0), (0, 1.14, 0), (0, 1.3, 0), (0, 1.43, 0), (0, 1.53, 0), (0, 1.62, 0), (-.19, 1.45, 0), (.19, 1.45, 0)],
                 [.135, .145, .14, .165, .16, .058, .052, .072, .072], edges=[(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 7), (4, 8)], sub=2)
for v in tor.data.vertices:  # flatten front-back (game z = -blender y), slight chest forward
    g = gxyz(v.co)
    k = .64 if g[1] < 1.5 else .9
    v.co.y *= k
def tor_w(g):
    x, y, z = g
    if y > 1.53: return blend('spine', 'head', (y - 1.53) / .06)
    if y < 1.0: return blend('hips', 'spine', (y - .93) / .07)
    return {'spine': 1}
def tor_r(g):
    x, y, z = g
    if y > 1.54: return REG['skin']
    if .885 < y < .935: return REG['belt']
    if y < .9: return REG['pants']
    if y > 1.47 and abs(x) < .06 and z > .03: return REG['skin']  # open collar
    return REG['shirt']
parts.append((tor, tor_w, tor_r))

# arms
for s, n in ((-1, 'R'), (1, 'L')):
    x = s * .215
    a = skin_chain('arm' + n, [(x, 1.47, 0), (x, 1.31, 0), (x, 1.18, 0), (x, 1.05, 0), (x, .935, 0), (x, .89, .005), (x, .84, .01), (x - s * .03, .9, .04)],
                   [.06, .057, .048, .045, .038, (.042, .03), (.038, .026), .018], edges=[(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 7)], sub=1)
    def aw(g, n=n):
        y = g[1]
        if y > 1.2: return {'sh' + n: 1}
        if y > 1.15: return blend('sh' + n, 'el' + n, (1.2 - y) / .05)
        if y > .945: return {'el' + n: 1}
        return blend('el' + n, 'ha' + n, (.945 - y) / .03)
    def ar(g):
        y = g[1]
        if y > 1.17: return REG['shirt']
        if y > .95: return REG['sleeve']
        return REG['skin']
    parts.append((a, aw, ar))

# legs
for s, n in ((-1, 'R'), (1, 'L')):
    x = s * .1
    l = skin_chain('leg' + n, [(x, .93, 0), (x, .7, 0), (x, .48, 0), (x, .27, 0), (x, .1, -.005), (x, .05, -.035), (x, .04, .06), (x, .035, .14)],
                   [.088, .078, .062, .055, .048, .05, (.05, .04), (.045, .035)], sub=1)
    def lw(g, n=n):
        y = g[1]
        if y > .51: return {'hp' + n: 1}
        if y > .44: return blend('hp' + n, 'kn' + n, (.51 - y) / .07)
        return {'kn' + n: 1}
    def lr(g):
        return REG['shoes'] if g[1] < .115 else REG['pants']
    parts.append((l, lw, lr))

# head with face
def headb(bm):
    m = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=.125)
    bmesh.ops.scale(bm, vec=Vector((1, 1.03, 1.12)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=V(0, 1.705, 0), verts=bm.verts)
head = bm_obj('head', headb)
feat = []
def feature(o): feat.append(o); return o
mtmp = mat('tmp')
for sx in (-1, 1):
    feature(sph('ewhite', .021, sx * .045, 1.728, .105, mtmp, sx=1, sy=.85, sz=.7, seg=10, rings=6)).name = 'f_white'
    feature(sph('pupil', .012, sx * .045, 1.727, .119, mtmp, sx=1, sy=1.1, sz=.5, seg=8, rings=6)).name = 'f_eye'
    feature(box('brow', .05, .012, .014, sx * .047, 1.768, .118, mtmp, bev=.004, rot=(0, 0, -sx * .1))).name = 'f_hair'
    feature(sph('ear', .032, sx * .124, 1.705, 0, mtmp, sx=.45, sy=1, sz=.8, seg=8, rings=6)).name = 'f_skin'
feature(sph('nose', .022, 0, 1.69, .128, mtmp, sx=.8, sy=1.1, sz=.9, seg=8, rings=6)).name = 'f_skin2'
feature(box('mouth', .05, .01, .012, 0, 1.646, .121, mtmp, bev=.004)).name = 'f_lips'
def feat_r(o):
    nm = o.name
    return REG['white'] if 'white' in nm else REG['eye'] if 'eye' in nm else REG['hair'] if 'hair' in nm else REG['lips'] if 'lips' in nm else REG['skin']
for f in feat:
    parts.append((f, lambda g: {'head': 1}, (lambda r: (lambda g: r))(feat_r(f))))
parts.append((head, lambda g: {'head': 1}, lambda g: REG['skin']))

# assign weights/regions, then join body
def finalize(o, wfn, rfn, regdict=None):
    o.data.transform(o.matrix_world); o.matrix_world.identity()
    for bn in BONES:
        if bn not in o.vertex_groups: o.vertex_groups.new(name=bn)
    for v in o.data.vertices:
        g = gxyz(v.co)
        for bn, w in wfn(g).items():
            if w > 0: o.vertex_groups[bn].add([v.index], w, 'REPLACE')
    uv = o.data.uv_layers.new(name='reg')
    for poly in o.data.polygons:
        r = rfn(gxyz(poly.center))
        for li in poly.loop_indices:
            uv.data[li].uv = ((r + .5) / 16, .5)
    for p in o.data.polygons: p.use_smooth = True
body_parts = []
for o, wf, rf in parts:
    finalize(o, wf, rf); body_parts.append(o)
skinm = mat('char', (.8, .8, .8))
body = join(body_parts, 'body')
body.data.materials.clear(); body.data.materials.append(skinm)

# hair variants
def cap(name, r, c, cut_front, cut_back, sx=1, sy=1.08, sz=1.04, segs=(22, 14)):
    def b(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=r)
        bmesh.ops.scale(bm, vec=Vector((sx, sz, sy)), verts=bm.verts)
        kill = []
        for v in bm.verts:
            dy = v.co.z; dz = -v.co.y
            lim = cut_back + (cut_front - cut_back) * (dz / (r * sz) * .5 + .5)
            if dy < lim: kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=-.012) if hasattr(bmesh.ops, 'solidify') else None
        bmesh.ops.translate(bm, vec=V(*c), verts=bm.verts)
    return bm_obj(name, b)
hairs = {}
hairs['hair_short'] = [cap('hs', .137, (0, 1.712, -.008), .075, -.03)]
hairs['hair_buzz'] = [cap('hz', .13, (0, 1.708, -.004), .08, -.02)]
hairs['hair_long'] = [cap('hl', .138, (0, 1.712, -.008), .07, -.06), sph('hl2', .13, 0, 1.6, -.065, mtmp, sx=1.08, sy=1.55, sz=.55, seg=16, rings=10)]
hairs['hair_bun'] = [cap('hb', .136, (0, 1.712, -.008), .072, -.04), sph('hb2', .058, 0, 1.84, -.1, mtmp, seg=12, rings=8)]
hairs['hair_afro'] = [cap('ha', .175, (0, 1.735, -.01), .045, -.06, sx=1.05, sy=.95, sz=1.05, segs=(24, 16))]
accs = {}
accs['acc_headset'] = [torus('band', .142, .011, 0, 1.712, 0, mtmp, seg=20, rseg=6, arc=math.pi), cyl('cupR', .042, .042, .03, -.137, 1.705, 0, mtmp, seg=14, rot=(0, 0, math.pi / 2)),
                       cyl('cupL', .042, .042, .03, .137, 1.705, 0, mtmp, seg=14, rot=(0, 0, math.pi / 2)), box('boom', .012, .012, .14, -.125, 1.66, .07, mtmp, rot=(0, .35, 0)), sph('mic', .016, -.09, 1.655, .13, mtmp, seg=8, rings=6)]
accs['acc_glasses'] = [torus('gl', .03, .004, -.045, 1.728, .133, mtmp, seg=16, rseg=5), torus('gr', .03, .004, .045, 1.728, .133, mtmp, seg=16, rseg=5), box('gb', .03, .006, .006, 0, 1.733, .133, mtmp),
                       box('gtl', .005, .006, .13, -.077, 1.733, .07, mtmp), box('gtr', .005, .006, .13, .077, 1.733, .07, mtmp)]
accs['acc_tie'] = [box('tie', .055, .26, .012, 0, 1.27, .112, mtmp, bev=.003), box('knot', .045, .045, .02, 0, 1.425, .11, mtmp, bev=.008), box('colL', .07, .05, .02, -.035, 1.47, .1, mtmp, rot=(.3, 0, .5)), box('colR', .07, .05, .02, .035, 1.47, .1, mtmp, rot=(.3, 0, -.5))]
accs['acc_lanyard'] = [box('card', .065, .09, .006, 0, 1.17, .116, mtmp, bev=.002), box('st1', .012, .3, .005, -.045, 1.33, .113, mtmp, rot=(0, 0, -.22)), box('st2', .012, .3, .005, .045, 1.33, .113, mtmp, rot=(0, 0, .22))]
def reg_of(name, nm):
    if name.startswith('hair'): return REG['hair']
    if name == 'acc_tie': return REG['white'] if nm.startswith('col') else REG['tie']
    if name == 'acc_lanyard': return REG['badge'] if nm == 'card' else REG['strap']
    return REG['acc']
extras = []
for name, objs in list(hairs.items()) + list(accs.items()):
    bone = 'spine' if name in ('acc_tie', 'acc_lanyard') else 'head'
    for o in objs:
        r = reg_of(name, o.name)
        finalize(o, (lambda b: (lambda g: {b: 1}))(bone), (lambda r: (lambda g: r))(r))
    j = join(objs, name); j.data.materials.clear(); j.data.materials.append(skinm); extras.append(j)

for o in [body] + extras:
    for bn in BONES:
        if bn not in o.vertex_groups: o.vertex_groups.new(name=bn)
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = rig
    o.parent = rig
    print(o.name, 'verts', len(o.data.vertices), 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons))
select_only([rig, body] + extras, rig)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/char.glb', export_format='GLB', use_selection=True, export_texcoords=True, export_normals=True, export_materials='EXPORT',
                          export_skins=True, export_animations=False, export_yup=True, export_apply=False)
print('done')
