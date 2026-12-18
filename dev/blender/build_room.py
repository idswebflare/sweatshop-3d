import sys, math, time, os
sys.path.insert(0, '/home/claude/blend')
import bpy
from blib import *

SAMPLES = int(os.environ.get('SAMPLES', '48'))
RES = int(os.environ.get('RES', '2048'))
OUT = '/home/claude/blend/out'
os.makedirs(OUT, exist_ok=True)
sc = reset()
sc.cycles.samples = SAMPLES
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 0; sc.cycles.transmission_bounces = 0
sc.cycles.use_light_tree = True
sc.render.bake.margin = 6

RW, RD, RH = 12, 9, 3.2
G = 0.55
M = {k: mat(k, (G, G, G)) for k in ['carpet', 'concrete', 'wall', 'accent', 'trim', 'metal', 'wood', 'fabric', 'dark', 'light', 'plant', 'pot', 'chrome', 'water', 'steel']}
M['plant'] = mat('plant2', (0.25, 0.45, 0.2))
M['panel'] = mat('panel', (1, 1, 1), emit=0.0)
M['ceiling'] = mat('ceiling', (0.75, 0.75, 0.73))

room = []   # baked props+walls
def R(o): room.append(o); return o

# ---------- floor (own lightmap), two materials
import bmesh
bm = bmesh.new()
uv0 = bm.loops.layers.uv.new('tile'); uvl = bm.loops.layers.uv.new('lm')
def quad(x0, z0, x1, z1, mi):
    vs = [bm.verts.new(V(x, 0, z)) for x, z in [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]]
    f = bm.faces.new(vs); f.material_index = mi
    for lp in f.loops:
        co = lp.vert.co; gx, gz = co.x, -co.y
        lp[uv0].uv = (gx / 1.2, gz / 1.2)
        lp[uvl].uv = ((gx + RW) / (2 * RW), 1 - (gz + RD) / (2 * RD))
quad(-RW, -5.6, RW, RD, 0); quad(-RW, -RD, RW, -5.6, 1)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free()
floor = bpy.data.objects.new('floor', me); sc.collection.objects.link(floor)
me.materials.append(M['carpet']); me.materials.append(M['concrete'])
for p in me.polygons:
    if p.normal.z < 0: p.flip()

# ---------- ceiling (occluder, not baked) + panels
ceil = box('ceiling', 2 * RW + .4, .1, 2 * RD + .4, 0, RH + .05, 0, M['ceiling'])
panels = []
for i in range(-3, 4):
    for k in range(-2, 3):
        x, z = i * 3.3, k * 3.4 + .4
        panels.append(box('pn', 1.2, .02, .6, x, RH - .01, z, M['panel']))
        R(box('pnf', 1.28, .025, .68, x, RH - .0125, z, M['metal']))  # frame trim
for x, z in [(-8.2, -3.1), (8.2, -3.1), (-8.2, 4.1), (8.2, 4.1), (0, -6.2), (0, 7)]:
    R(box('vent', .6, .02, .6, x, RH - .011, z, M['dark']))
# ---------- walls (thick boxes outside the room)
occ = [box('oW1', .3, RH + .2, RD - .45, -RW - .16, RH / 2, -(RD + .75 + .3) / 2 - .0, M['wall']), box('oW2', .3, RH + .2, RD - .45, -RW - .16, RH / 2, (RD + .75 + .3) / 2, M['wall']),
       box('oCabB', .3, 3.0, 2.2, -13.78, 1.4, 0, M['wall']), box('oCabS1', 1.9, 3.0, .3, -12.85, 1.4, -.92, M['wall']), box('oCabS2', 1.9, 3.0, .3, -12.85, 1.4, .92, M['wall']), box('oCabT', 1.9, .3, 2.2, -12.85, 2.72, 0, M['wall']), box('oCabF', 1.9, .3, 2.2, -12.85, -.16, 0, M['wall']), box('oE', .3, RH + .2, 2 * RD + .6, RW + .16, RH / 2, 0, M['wall']), box('oS', 2 * RW + .6, RH + .2, .3, 0, RH / 2, RD + .16, M['wall'])]
def vq(name, pts, nrm, m):
    bm = bmesh.new(); vs = [bm.verts.new(V(*p)) for p in pts]; f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f]); bm.normal_update()
    if f.normal.dot(V(*nrm)) < 0: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
R(vq('wW1', [(-RW, 0, -RD), (-RW, 0, -.72), (-RW, RH, -.72), (-RW, RH, -RD)], (1, 0, 0), M['wall']))
R(vq('wW2', [(-RW, 0, .72), (-RW, 0, RD), (-RW, RH, RD), (-RW, RH, .72)], (1, 0, 0), M['wall']))
R(vq('wW3', [(-RW, 2.3, -.72), (-RW, 2.3, .72), (-RW, RH, .72), (-RW, RH, -.72)], (1, 0, 0), M['wall']))
# elevator car behind the doorway
M['cabwall'] = mat('cabwall', (G, G, G)); M['cabfloor'] = mat('cabfloor', (.35, .35, .35)); M['cabceil'] = mat('cabceil', (.7, .7, .7))
CX0, CX1, CW, CH = -13.6, -12.0, .75, 2.55
R(vq('cabF', [(CX0, .002, -CW), (CX1, .002, -CW), (CX1, .002, CW), (CX0, .002, CW)], (0, 1, 0), M['cabfloor']))
R(vq('cabC', [(CX0, CH, -CW), (CX1, CH, -CW), (CX1, CH, CW), (CX0, CH, CW)], (0, -1, 0), M['cabceil']))
R(vq('cabB', [(CX0, 0, -CW), (CX0, 0, CW), (CX0, CH, CW), (CX0, CH, -CW)], (1, 0, 0), M['cabwall']))
R(vq('cabS1', [(CX0, 0, -CW), (CX1, 0, -CW), (CX1, CH, -CW), (CX0, CH, -CW)], (0, 0, 1), M['cabwall']))
R(vq('cabS2', [(CX0, 0, CW), (CX1, 0, CW), (CX1, CH, CW), (CX0, CH, CW)], (0, 0, -1), M['cabwall']))
R(cyl('rail', .02, .02, 1.3, CX0 + .06, .95, 0, M['steel'], seg=10, rot=(math.pi / 2, 0, 0)))
for z in (-.66, .66):
    R(cyl('rails', .02, .02, 1.2, -12.9, .95, z, M['steel'], seg=10, rot=(0, 0, math.pi / 2)))
R(box('cabPanel', .22, .5, .02, -12.35, 1.25, CW - .012, M['dark']))
for k in range(5):
    R(cyl('cbtn', .018, .018, .012, -12.35, 1.05 + k * .09, CW - .025, M['light'], seg=10, rot=(math.pi / 2, 0, 0)))
R(box('cabLight', .8, .02, .5, -12.8, CH - .011, 0, M['panel']))
R(box('kick', 1.6, .1, .02, -12.8, .05, -CW + .01, M['steel'])); R(box('kick2', 1.6, .1, .02, -12.8, .05, CW - .01, M['steel']))
R(vq('wE', [(RW, 0, -RD), (RW, 0, RD), (RW, RH, RD), (RW, RH, -RD)], (-1, 0, 0), M['wall']))
R(vq('wS', [(-RW, 0, RD), (RW, 0, RD), (RW, RH, RD), (-RW, RH, RD)], (0, 0, -1), M['wall']))
# north window wall: sill, head, mullions, transom
R(box('sill', 2 * RW, .12, .2, 0, .06, -RD, M['trim']))
R(box('head', 2 * RW, .16, .2, 0, RH - .08, -RD, M['trim']))
R(box('trans', 2 * RW, .05, .1, 0, 2.45, -RD, M['trim']))
for i in range(13):
    R(box('mul', .09, RH, .14, -RW + i * 2, RH / 2, -RD, M['trim']))
# baseboards + accent stripe
R(box('bbW', .03, .12, 2 * RD, -RW + .015, .06, 0, M['trim'])); R(box('bbE', .03, .12, 2 * RD, RW - .015, .06, 0, M['trim'])); R(box('bbS', 2 * RW, .12, .03, 0, .06, RD - .015, M['trim']))
R(box('acW1', .02, .12, 8.0, -RW + .01, 1.05, -5, M['accent'])); R(box('acW2', .02, .12, 7.9, -RW + .01, 1.05, 5.05, M['accent']))
R(box('acE1', .02, .12, 7.3, RW - .01, 1.05, -5.35, M['accent'])); R(box('acE2', .02, .12, 3.4, RW - .01, 1.05, 3.6, M['accent']))
R(box('acS', 2 * RW - .2, .12, .02, 0, 1.05, RD - .01, M['accent']))
# ---------- pillars
for x, z in [(-4.4, -7.2), (4.4, -7.2), (-4.4, 5.4), (4.4, 5.4)]:
    R(box('pil', .6, RH, .6, x, RH / 2, z, M['wall'], bev=.02))
    R(box('pilb', .64, .12, .64, x, .06, z, M['trim'], bev=.01))
    for sx in (-1, 1):
        for sz in (-1, 1):
            R(box('pilg', .05, 1.2, .05, x + sx * .29, .7, z + sz * .29, M['steel']))
# ---------- elevator frame (doors are separate in game)
R(box('elJ1', .25, 2.6, .23, -RW + .1, 1.3, -.835, M['steel'], bev=.01))
R(box('elJ2', .25, 2.6, .23, -RW + .1, 1.3, .835, M['steel'], bev=.01))
R(box('elH', .25, .3, 1.9, -RW + .1, 2.45, 0, M['steel'], bev=.01))
R(box('elBtn', .06, .3, .16, -RW + .03, 1.2, -1.2, M['steel'], bev=.01))
R(box('elInd', .06, .26, .5, -RW + .03, 2.45, 0, M['dark']))
# ---------- lounge
R(box('sofaB', 2.2, .42, .85, 8.6, .21, 8.5, M['fabric'], bev=.04))
R(box('sofaBk', 2.2, .55, .22, 8.6, .62, 8.84, M['fabric'], bev=.06))
for x in (7.5, 9.7):
    R(box('sofaA', .2, .58, .85, x, .32, 8.5, M['fabric'], bev=.06))
for x in (8.08, 9.12):
    R(box('cush', 1.0, .12, .72, x, .48, 8.44, M['fabric'], bev=.05, seg=3))
    R(box('bcush', .95, .42, .14, x, .76, 8.68, M['fabric'], bev=.06, seg=3, rot=(-.15, 0, 0)))
R(box('ctab', 1.1, .04, .56, 8.6, .42, 7.4, M['wood'], bev=.01))
for dx in (-.48, .48):
    for dz in (-.22, .22):
        R(cyl('ctl', .02, .02, .4, 8.6 + dx, .2, 7.4 + dz, M['steel'], seg=8))
R(box('mag', .3, .02, .22, 8.4, .45, 7.38, M['light']))
R(box('cnt', .66, .88, 2.4, 11.64, .44, 6.6, M['light'], bev=.01))
R(box('cntT', .74, .05, 2.46, 11.62, .905, 6.6, M['dark'], bev=.01))
for z in (5.8, 6.6, 7.4):
    R(box('cntH', .02, .02, .18, 11.3, .75, z, M['steel']))
    R(box('cntG', .005, .8, .01, 11.305, .44, z + .4, M['trim']))
R(box('cofM', .38, .44, .34, 11.7, 1.15, 6.0, M['dark'], bev=.03))
R(box('cofT', .3, .05, .2, 11.62, .97, 5.95, M['steel'])); R(cyl('cofC', .035, .03, .09, 11.55, 1.0, 5.95, M['light'], seg=10))
R(box('micro', .46, .3, .38, 11.68, 1.08, 7.2, M['steel'], bev=.02))
R(box('microD', .02, .22, .28, 11.44, 1.08, 7.14, M['dark']))
R(cyl('mug1', .036, .032, .1, 11.4, .98, 6.5, M['light'], seg=10)); R(cyl('mug2', .036, .032, .1, 11.4, .98, 6.66, M['accent'], seg=10))
R(box('wcB', .34, .92, .34, 11.55, .46, 4.45, M['light'], bev=.03))
R(cyl('wcBot', .16, .16, .4, 11.55, 1.12, 4.45, M['water'], seg=16)); R(sph('wcDome', .16, 11.55, 1.32, 4.45, M['water'], sy=.6, seg=16))
R(box('vend', .92, 1.9, 1.0, -11.5, .95, 7.8, M['dark'], bev=.02))
R(box('vendT', .04, .3, .2, -11.03, .45, 7.8, M['steel']))
# kiosk
R(box('kB', .66, .12, .5, 0, .06, 8.55, M['dark'], bev=.03)); R(box('kP', .12, 1.0, .12, 0, .6, 8.6, M['steel'], bev=.02))
R(box('kS', .62, .42, .08, 0, 1.35, 8.5, M['dark'], bev=.015, rot=(.5, 0, 0)))
# printer
R(box('prB', .62, .72, .68, 11.45, .36, -3.3, M['light'], bev=.02)); R(box('prT', .56, .2, .6, 11.45, .82, -3.3, M['light'], bev=.03))
R(box('prO', .03, .08, .32, 11.13, .78, -3.3, M['dark'])); R(box('prP', .26, .02, .34, 11.32, .93, -3.3, M['light']))
# bin
R(cyl('bin', .17, .15, .42, 11.6, .21, -6.3, M['dark'], seg=16))
# plants
import random
random.seed(4)
for (x, z, s) in [(-11.4, -8.4, 1), (11.4, -8.4, 1.1), (-4.6, 8.55, .85), (4.6, 8.55, .9)]:
    R(cyl('pot', .24 * s, .18 * s, .44 * s, x, .22 * s, z, M['pot'], seg=16))
    R(cyl('soil', .22 * s, .22 * s, .02, x, .43 * s, z, M['dark'], seg=16))
    for k in range(16):
        a = k / 16 * 6.283 + random.random() * .3
        tilt = .25 + random.random() * .55
        L = (.45 + random.random() * .4) * s
        cx, cy, cz = x + math.cos(a) * L * .35 * math.sin(tilt), .45 * s + L * .5 * math.cos(tilt), z + math.sin(a) * L * .35 * math.sin(tilt)
        R(sph('leaf', .1 * s, cx, cy, cz, M['plant'], sx=.55, sy=L / .2 / s * .9, sz=.18, seg=8, rings=6, rot=(math.sin(a) * tilt, 0, -math.cos(a) * tilt)))
# armory rack (bats are separate in game)
R(box('rack', .08, 1.6, 3.4, RW - .05, 1.45, 0, M['wood'], bev=.02))
R(box('rk1', .12, .05, 3.3, RW - .1, .72, 0, M['dark'])); R(box('rk2', .12, .05, 3.3, RW - .1, 2.18, 0, M['dark']))
for k in range(6):
    R(box('hook', .1, .04, .1, RW - .12, 2.05, -1.25 + k * .5, M['steel']))
R(box('armSignB', .04, .4, 1.9, RW - .03, 2.55, 0, M['dark']))
# whiteboard frame + tray
R(box('wbF', .04, 1.2, 2.1, RW - .03, 1.55, -5.6, M['steel'], bev=.01)); R(box('wbT', .1, .03, 1.6, RW - .07, .96, -5.6, M['steel']))
# poster frames (posters are planes in game)
for (x, y, z, ry) in [(-3.2, 1.75, RD, 0), (3.2, 1.75, RD, 0), (8.6, 1.85, RD, 0)]:
    R(box('pf', .88, 1.14, .03, x, y, z - .015, M['dark']))
for z in (-6.2, 4.3):
    R(box('pf', .03, 1.14, .88, -RW + .015, 1.75, z, M['dark']))
R(box('signB', .03, .7, 1.36, -RW + .015, 2.0, -2.3, M['dark']))
R(torus('clockR', .33, .025, 0, 2.55, RD - .03, M['dark'], seg=32, rseg=8))

# ---------- join + UV
roomO = join(room, 'room')
smart_uv(roomO, 'lm', margin=0.0035)
for o in panels: pass
panelO = join(panels, 'panels')
print('room verts', len(roomO.data.vertices), 'faces', len(roomO.data.polygons))

# ---------- lights
def setup(day):
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    for i in range(-3, 4):
        for k in range(-2, 3):
            area_light('A', 1.15, .55, i * 3.3, RH - .03, k * 3.4 + .4, float(os.environ.get('PANELW', '55')))
    area_light('Acab', .75, .45, -12.8, 2.52, 0, 22)
    if day:
        sun_light('Sun', (-7, -15, 26), float(os.environ.get('SUNS', '4.0')), 0.8)
        world((0.55, 0.72, 1.0), float(os.environ.get('SKYS', '1.2')))
    else:
        world((0.05, 0.07, 0.14), 0.25)

def bake_pair(objs, name, w, h):
    out = {}
    for day in (1, 0):
        setup(day)
        img = bpy.data.images.new(name + ('_d' if day else '_n'), w, h, float_buffer=True)
        t = time.time(); bake_into(objs, img); print(name, 'day' if day else 'night', 'baked in', round(time.time() - t, 1), 's', flush=True)
        save_float(img, f'{OUT}/{name}_{"d" if day else "n"}.exr')
bake_pair([floor], 'floor', RES * 3 // 4, RES * 9 // 16)
bake_pair([roomO], 'room', RES, RES)

# ---------- export (geometry only; lightmaps handled separately)
for o in bpy.data.objects:
    if o.type == 'LIGHT': bpy.data.objects.remove(o)
for m in bpy.data.materials:
    n = m.node_tree.nodes.get('BAKE')
    if n: m.node_tree.nodes.remove(n)
bpy.data.objects.remove(ceil)
for o in occ: bpy.data.objects.remove(o)
floor.data.uv_layers.active = floor.data.uv_layers['tile']
select_only([floor, roomO, panelO])
bpy.ops.export_scene.gltf(filepath=f'{OUT}/room.glb', export_format='GLB', use_selection=True, export_texcoords=True, export_normals=True,
                          export_materials='EXPORT', export_yup=True, export_apply=True)
print('done')
