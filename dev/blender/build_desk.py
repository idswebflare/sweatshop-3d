import sys, math, time, os
sys.path.insert(0, '/home/claude/blend')
import bpy, bmesh
from blib import *

SAMPLES = int(os.environ.get('SAMPLES', '64')); RES = int(os.environ.get('RES', '1024'))
OUT = '/home/claude/blend/out'
sc = reset(); sc.cycles.samples = SAMPLES; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3
G = .55
M = {k: mat('d_' + k, (G, G, G)) for k in ['wood', 'metal', 'dark', 'partition', 'light', 'paper', 'keys', 'pad', 'plant', 'pot', 'chrome', 'seat']}
d = []
def D(o): d.append(o); return o
# desktop + frame
D(box('top', 1.6, .04, .8, 0, .73, 0, M['wood'], bev=.012, seg=3))
for sx in (-1, 1):
    x = sx * .72
    for sz in (-1, 1):
        D(box('post', .05, .69, .05, x, .36, sz * .3, M['metal'], bev=.008))
    D(box('foot', .06, .04, .74, x, .02, 0, M['metal'], bev=.01))
    D(box('rail', .05, .04, .7, x, .69, 0, M['metal'], bev=.006))
D(box('beam', 1.4, .05, .05, 0, .67, -.3, M['metal'], bev=.006))
D(box('modesty', 1.46, .38, .02, 0, .48, -.36, M['dark']))
# partition
D(box('part', 1.62, 1.18, .045, 0, .65, -.43, M['partition'], bev=.01))
D(box('pcap', 1.7, .03, .07, 0, 1.255, -.43, M['metal'], bev=.008))
for sx in (-1, 1):
    D(box('ppost', .04, 1.27, .07, sx * .83, .63, -.43, M['metal'], bev=.008))
# monitor
D(box('bezel', .58, .36, .03, 0, 1.04, -.222, M['dark'], bev=.008))
D(box('mback', .48, .26, .04, 0, 1.03, -.255, M['dark'], bev=.02))
D(box('neck', .05, .25, .03, 0, .87, -.26, M['dark'], bev=.008))
D(box('mbase', .24, .016, .17, 0, .758, -.22, M['dark'], bev=.006))
D(box('mled', .01, .006, .004, .25, .868, -.2065, M['light']))
# keyboard, mouse
D(box('kb', .44, .022, .15, 0, .762, .12, M['dark'], bev=.006))
D(box('keys', .41, .008, .11, 0, .775, .125, M['keys']))
D(box('pad', .25, .004, .21, .36, .752, .13, M['pad'], bev=.002))
D(sph('mouse', .035, .36, .765, .13, M['dark'], sx=1, sy=.55, sz=1.5, seg=12, rings=8))
# pc tower
D(box('pc', .2, .42, .44, .55, .21, -.06, M['dark'], bev=.012))
D(box('pcf', .004, .3, .015, .449, .24, .16, M['light']))
# decor
D(cyl('mug', .042, .036, .1, -.56, .8, .06, M['light'], seg=14)); D(torus('mugh', .028, .008, -.605, .8, .06, M['light'], seg=12, rseg=6, rot=(0, math.pi / 2, 0)))
D(box('papers', .23, .03, .31, -.46, .767, -.15, M['paper'], rot=(0, .15, 0)))
D(box('papers2', .22, .012, .3, -.44, .788, -.13, M['paper'], rot=(0, -.08, 0)))
D(cyl('ppot', .055, .045, .1, -.64, .8, -.3, M['pot'], seg=12))
for k in range(7):
    a = k / 7 * 6.283
    D(sph('pl', .05, -.64 + math.cos(a) * .03, .9 + (k % 3) * .02, -.3 + math.sin(a) * .03, M['plant'], sx=.5, sy=1.6, sz=.25, seg=8, rings=6, rot=(math.sin(a) * .5, 0, -math.cos(a) * .5)))
D(cyl('pens', .03, .03, .1, .62, .8, -.28, M['dark'], seg=10))
# chair (origin at chair centre, back toward +z), placed at seat position z=.78 for bake
c = []
def C(o): c.append(o); return o
CZ = .78
C(box('seat', .5, .09, .48, 0, .46, CZ, M['seat'], bev=.04, seg=3))
C(box('back', .46, .56, .07, 0, .85, CZ + .27, M['seat'], bev=.03, seg=3, rot=(.12, 0, 0)))
C(box('spine', .06, .32, .04, 0, .6, CZ + .25, M['dark'], bev=.01))
C(box('sbase', .3, .04, .3, 0, .4, CZ, M['dark'], bev=.01))
C(cyl('lift', .028, .028, .3, 0, .26, CZ, M['chrome'], seg=12))
C(cyl('hub', .06, .05, .06, 0, .1, CZ, M['dark'], seg=12))
for k in range(5):
    a = k / 5 * 6.283
    C(box('leg', .05, .035, .3, math.sin(a) * .15, .08, CZ + math.cos(a) * .15, M['dark'], bev=.01, rot=(0, a, 0)))
    C(sph('cast', .032, math.sin(a) * .3, .035, CZ + math.cos(a) * .3, M['dark'], sx=1, sy=1, sz=.8, seg=10, rings=6))
for sx in (-1, 1):
    C(box('arm', .04, .2, .04, sx * .27, .56, CZ + .02, M['dark'], bev=.01))
    C(box('armp', .07, .03, .28, sx * .27, .67, CZ, M['dark'], bev=.012))
desk = join(d, 'desk'); chair = join(c, 'chair')
# chair geometry back to its own origin (local), object at origin
for v in chair.data.vertices:
    v.co.y += CZ  # blender y = -game z
print('desk verts', len(desk.data.vertices), 'chair verts', len(chair.data.vertices))
# shared lightmap UV for both
for o in (desk, chair):
    o.data.uv_layers.new(name='lm')
select_only([desk, chair])
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004, area_weight=0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
# bake setup: chair placed in seat position, floor + ceiling occluders, office lights grid
chair.location = V(0, 0, CZ)
floor = plane('floorocc', 12, 12, 0, 0, 0, mat('d_occ', (.45, .45, .45)))
for i in (-1, 0, 1):
    for k in (-1, 0, 1):
        area_light('A', 1.15, .55, i * 3.3, 3.17, k * 3.4 + .4, 55)
world((.6, .62, .66), .5)
img = bpy.data.images.new('desk_lm', RES, RES, float_buffer=True)
t = time.time(); bake_into([desk, chair], img); print('desk baked', round(time.time() - t, 1), flush=True)
save_float(img, f'{OUT}/desk_d.exr')
# export desk + chair (chair origin back at 0)
chair.location = (0, 0, 0)
for o in list(bpy.data.objects):
    if o.name not in ('desk', 'chair'): bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.nodes.get('BAKE'): m.node_tree.nodes.remove(m.node_tree.nodes['BAKE'])
select_only([desk, chair])
bpy.ops.export_scene.gltf(filepath=f'{OUT}/desk.glb', export_format='GLB', use_selection=True, export_texcoords=True, export_normals=True, export_materials='EXPORT', export_yup=True, export_apply=True)
print('done')
