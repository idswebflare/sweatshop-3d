"""Shared Blender helpers. Game coords: x right, y up, z toward viewer (three.js). Blender: Z up.
game (x,y,z) -> blender (x,-z,y)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

def V(x, y, z):
    return Vector((x, -z, y))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    return sc

_mats = {}
def mat(name, col=(0.5, 0.5, 0.5), emit=0.0, rough=0.7):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1)
        b.inputs['Emission Strength'].default_value = emit
    _mats[name] = m
    return m

def _obj(name, bm, m, loc_game=(0, 0, 0), rot_game=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if m is not None:
        me.materials.append(m)
    # game rotation (euler XYZ in game space) -> blender
    rx, ry, rz = rot_game
    R = (Matrix.Rotation(rz, 4, 'Y') @ Matrix.Rotation(ry, 4, 'Z') @ Matrix.Rotation(-rx, 4, 'X')) if False else None
    ob.matrix_world = Matrix.Translation(V(*loc_game)) @ game_rot(rx, ry, rz)
    return ob

def game_rot(rx, ry, rz):
    # three.js Euler XYZ: R = Rx*Ry*Rz in game space. Convert axes: game X->blender X, game Y->blender Z, game Z->blender -Y
    Rx = Matrix.Rotation(rx, 4, Vector((1, 0, 0)))
    Ry = Matrix.Rotation(ry, 4, Vector((0, 0, 1)))
    Rz = Matrix.Rotation(rz, 4, Vector((0, -1, 0)))
    return Rx @ Ry @ Rz

def box(name, w, h, d, x, y, z, m, bev=0.0, seg=2, rot=(0, 0, 0)):
    """w along game x, h along game y, d along game z; centered at (x,y,z)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((w, d, h)), verts=bm.verts)
    if bev > 0:
        bev = min(bev, w * 0.45, h * 0.45, d * 0.45)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    return _obj(name, bm, m, (x, y, z), rot)

def cyl(name, r1, r2, h, x, y, z, m, seg=16, rot=(0, 0, 0), caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h)
    return _obj(name, bm, m, (x, y, z), rot)

def sph(name, r, x, y, z, m, sx=1, sy=1, sz=1, seg=12, rings=8, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=Vector((sx, sz, sy)), verts=bm.verts)
    return _obj(name, bm, m, (x, y, z), rot)

def torus(name, R, r, x, y, z, m, seg=24, rseg=8, rot=(0, 0, 0), arc=2 * math.pi):
    bm = bmesh.new()
    verts = []
    for i in range(seg + (0 if arc >= 2 * math.pi - 1e-6 else 1)):
        a = arc * i / seg
        ring = []
        for k in range(rseg):
            b = 2 * math.pi * k / rseg
            px = (R + r * math.cos(b)) * math.cos(a)
            py = (R + r * math.cos(b)) * math.sin(a)
            pz = r * math.sin(b)
            ring.append(bm.verts.new((px, pz, py)))  # ring lies in game XY plane (blender XZ)
        verts.append(ring)
    n = len(verts)
    closed = arc >= 2 * math.pi - 1e-6
    for i in range(n if closed else n - 1):
        a, b = verts[i], verts[(i + 1) % n]
        for k in range(rseg):
            bm.faces.new((a[k], a[(k + 1) % rseg], b[(k + 1) % rseg], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, m, (x, y, z), rot)

def plane(name, w, d, x, y, z, m, rot=(0, 0, 0)):
    """horizontal plane (game XZ), normal +Y"""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=Vector((w, d, 1)), verts=bm.verts)
    return _obj(name, bm, m, (x, y, z), rot)

def select_only(objs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]

def join(objs, name):
    objs = [o for o in objs if o.type == 'MESH']
    select_only(objs)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o

def smart_uv(o, uvname='lm', margin=0.004, angle=66):
    select_only([o])
    me = o.data
    if uvname not in me.uv_layers:
        me.uv_layers.new(name=uvname)
    me.uv_layers.active = me.uv_layers[uvname]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')

def area_light(name, w, d, x, y, z, energy, color=(1, 0.97, 0.92)):
    L = bpy.data.lights.new(name, 'AREA')
    L.shape = 'RECTANGLE'; L.size = w; L.size_y = d; L.energy = energy; L.color = color
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    o.location = V(x, y, z)  # area light points along local -Z = blender down by default
    return o

def sun_light(name, dir_game, strength, angle_deg=1.0, color=(1, 0.95, 0.88)):
    L = bpy.data.lights.new(name, 'SUN')
    L.energy = strength; L.angle = math.radians(angle_deg); L.color = color
    o = bpy.data.objects.new(name, L)
    bpy.context.scene.collection.objects.link(o)
    d = V(*dir_game).normalized()  # direction light travels
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o

def world(col, strength):
    w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*col, 1)
    bg.inputs['Strength'].default_value = strength

def bake_into(objs, img, uvname='lm'):
    """Bake DIFFUSE lighting (direct+indirect, no color) of objs into img (all objs share img)."""
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers[uvname]
        for slot in o.material_slots:
            m = slot.material
            nt = m.node_tree
            n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
            n.name = 'BAKE'; n.image = img
            nt.nodes.active = n
    select_only(objs)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6, use_clear=True)

def save_float(img, path):
    """write bake result as float32 .npy (h,w,3), row 0 = bottom of image"""
    import numpy as np
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    np.save(path.replace('.exr', '.npy'), a.reshape(img.size[1], img.size[0], 4)[:, :, :3])
