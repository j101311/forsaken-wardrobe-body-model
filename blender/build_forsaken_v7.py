# Forsaken wardrobe v7 — original parametric body+head+garment shells for panel delivery.
# Obeys PROJECT_RECORD / MODELING_SPEC / FACE_SPEC. No Blizzard assets, no image-to-3D, no free zombie meshes.
import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Matrix

BODY_ROOT = r"E:\Users\86186\Documents\GitHub\forsaken-wardrobe-body-model"
FACE_ROOT = r"E:\Users\86186\Documents\GitHub\forsaken-wardrobe-face-model"
BODY_MODEL = os.path.join(BODY_ROOT, "model")
FACE_MODEL = os.path.join(FACE_ROOT, "model")
BODY_RENDERS = os.path.join(BODY_MODEL, "renders")
FACE_RENDERS = os.path.join(FACE_ROOT, "renders")
for d in (BODY_MODEL, FACE_MODEL, BODY_RENDERS, FACE_RENDERS):
    os.makedirs(d, exist_ok=True)

HEIGHT = 1.70
SHOULDER_W = 0.27 * HEIGHT  # ~0.459
WAIST_W = 0.14 * HEIGHT     # ~0.238
HEAD_H = HEIGHT / 8.4       # ~0.202

bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, rough=0.92, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        if "Emission Color" in b.inputs:
            b.inputs["Emission Color"].default_value = (*emit, 1)
            b.inputs["Emission Strength"].default_value = es
        elif "Emission" in b.inputs:
            b.inputs["Emission"].default_value = (*emit, 1)
            if "Emission Strength" in b.inputs:
                b.inputs["Emission Strength"].default_value = es
    return m


SKIN = mat("MAT_ForsakenSkin", (0.30, 0.34, 0.33), 0.94)
SKIN_D = mat("MAT_ForsakenSkinDark", (0.18, 0.21, 0.20), 0.95)
BONE = mat("MAT_Bone", (0.62, 0.56, 0.42), 0.86)
EYE = mat("MAT_EyeGlow", (0.18, 0.22, 0.04), 0.35, emit=(0.85, 1.0, 0.25), es=2.2)
HAIR = mat("MAT_Hair", (0.02, 0.02, 0.025), 0.75)
BROW = mat("MAT_Brow", (0.015, 0.015, 0.02), 0.7)
COAT = mat("MAT_CoatNavy", (0.012, 0.025, 0.07), 0.88)
COAT_D = mat("MAT_CoatDark", (0.008, 0.014, 0.04), 0.9)
TOP = mat("MAT_TopGray", (0.08, 0.09, 0.10), 0.9)
PANTS = mat("MAT_PantsBlack", (0.025, 0.025, 0.03), 0.9)
SHOE = mat("MAT_ShoeBlack", (0.02, 0.02, 0.025), 0.65)
SOLE = mat("MAT_ShoeSole", (0.08, 0.08, 0.09), 0.8)
METAL = mat("MAT_Zipper", (0.15, 0.16, 0.18), 0.5, metal=0.55)
STITCH = mat("MAT_Stitch", (0.05, 0.06, 0.06), 0.85)


def finish(o, material=None, smooth=True):
    if material is not None and o.data.materials:
        o.data.materials[0] = material
    elif material is not None:
        o.data.materials.append(material)
    if smooth and o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def apply_all(o):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.select_set(False)


def join_selected(name, material=None):
    objs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    if not objs:
        return None
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return finish(o, material)


def deselect_all():
    bpy.ops.object.select_all(action="DESELECT")


def tube(name, pts, radii, material, seg=24, subsurf=1):
    verts = []
    faces = []
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        if i == 0:
            tang = (P[1] - P[0]).normalized()
        elif i == len(P) - 1:
            tang = (P[-1] - P[-2]).normalized()
        else:
            tang = (P[i + 1] - P[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((0, 1, 0))
        n1 = tang.cross(up).normalized()
        n2 = tang.cross(n1).normalized()
        rx, ry = radii[i]
        for j in range(seg):
            a = 2 * math.pi * j / seg
            v = p + n1 * (math.cos(a) * rx) + n2 * (math.sin(a) * ry)
            verts.append(tuple(v))
    for i in range(len(P) - 1):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            c = (i + 1) * seg + (j + 1) % seg
            d = (i + 1) * seg + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append(tuple(P[0]))
    c1 = len(verts)
    verts.append(tuple(P[-1]))
    for j in range(seg):
        faces.append((c0, (j + 1) % seg, j))
        base = (len(P) - 1) * seg
        faces.append((c1, base + j, base + (j + 1) % seg))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if subsurf:
        mod = o.modifiers.new("sub", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = o
        deselect_all()
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        o.select_set(False)
    return finish(o, material)


def sphere(name, loc, scale, material, seg=32, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    apply_all(o)
    return finish(o, material)


def limb(name, a, b, r1, r2, material, verts=12):
    a = Vector(a)
    b = Vector(b)
    mid = (a + b) / 2
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=max(d.length, 1e-4), location=mid)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    if d.length > 1e-6:
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    apply_all(o)
    return finish(o, material)


def box(name, loc, scale, material, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    apply_all(o)
    if bevel > 0:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        o.select_set(False)
    return finish(o, material, smooth=False)


def torus(name, loc, major, minor, scale, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor, major_segments=36, minor_segments=10, location=loc, rotation=rot
    )
    o = bpy.context.object
    o.name = name
    o.scale = scale
    apply_all(o)
    return finish(o, material)


# -------- continuous head via landmark displacement on one sphere --------
def build_continuous_head():
    # Head center for hunched pose: forward (-Y), slightly down
    center = Vector((0.0, -0.30, 1.615))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=36, radius=1.0, location=center)
    head = bpy.context.object
    head.name = "SM_Forsaken_Head"
    # elliptical long face ~ head height 0.202, depth radius ~0.095x0.105x0.12
    head.scale = (0.092, 0.100, 0.118)
    apply_all(head)

    bm = bmesh.new()
    bm.from_mesh(head.data)
    bm.verts.ensure_lookup_table()

    def push(local_dir, strength, falloff, origin_offset=Vector((0, 0, 0)), axis_scale=Vector((1, 1, 1))):
        origin = center + origin_offset
        for v in bm.verts:
            # work in object space after apply: coords are world
            d = v.co - origin
            # anisotropic distance
            ad = Vector((d.x / axis_scale.x, d.y / axis_scale.y, d.z / axis_scale.z))
            dist = ad.length
            if dist < 1e-8:
                continue
            w = math.exp(-(dist * dist) / (2 * falloff * falloff))
            v.co += local_dir.normalized() * (strength * w)

    # rounder cheeks / oval face (widen mid face slightly, lengthen jaw)
    push(Vector((1, 0, 0)), 0.012, 0.07, Vector((0.04, -0.02, -0.02)), Vector((0.6, 1.0, 0.8)))
    push(Vector((-1, 0, 0)), 0.012, 0.07, Vector((-0.04, -0.02, -0.02)), Vector((0.6, 1.0, 0.8)))
    push(Vector((0, 0, -1)), 0.02, 0.08, Vector((0, -0.02, -0.08)), Vector((1.0, 1.0, 0.7)))  # longer chin
    push(Vector((0, -1, 0)), 0.018, 0.09, Vector((0, -0.06, -0.01)), Vector((1.1, 0.7, 1.0)))  # face forward

    # brow ridge
    push(Vector((0, -1, 0.35)), 0.016, 0.045, Vector((0, -0.07, 0.035)), Vector((1.2, 0.6, 0.5)))
    # eye sockets (pull back)
    for sx in (-1, 1):
        push(Vector((0, 1, -0.1)), 0.022, 0.028, Vector((0.032 * sx, -0.085, 0.01)), Vector((0.55, 0.45, 0.55)))
        # cheekbones
        push(Vector((0.4 * sx, -0.6, 0.1)), 0.012, 0.035, Vector((0.055 * sx, -0.06, -0.01)), Vector((0.6, 0.6, 0.6)))

    # nose bridge + tip
    push(Vector((0, -1, 0)), 0.018, 0.03, Vector((0, -0.095, 0.0)), Vector((0.35, 0.5, 0.7)))
    push(Vector((0, -1, -0.4)), 0.012, 0.022, Vector((0, -0.11, -0.025)), Vector((0.4, 0.4, 0.4)))

    # mouth region slight inset
    push(Vector((0, 1, 0)), 0.008, 0.03, Vector((0, -0.09, -0.055)), Vector((0.8, 0.5, 0.4)))
    # lips plump
    push(Vector((0, -1, 0)), 0.006, 0.02, Vector((0, -0.105, -0.05)), Vector((0.7, 0.4, 0.3)))

    # jaw / mandible mass
    push(Vector((0, 0, -1)), 0.01, 0.05, Vector((0, -0.04, -0.09)), Vector((1.0, 0.8, 0.5)))

    # ear bases (will add ear meshes later; leave slight bumps)
    for sx in (-1, 1):
        push(Vector((1 * sx, 0.2, 0)), 0.008, 0.025, Vector((0.085 * sx, 0.0, 0.0)), Vector((0.4, 0.6, 0.6)))

    # cranial top for hair coverage support
    push(Vector((0, 0, 1)), 0.01, 0.06, Vector((0, 0.02, 0.08)), Vector((1.0, 1.0, 0.6)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(head.data)
    bm.free()
    finish(head, SKIN)

    # eyes nested in sockets (emissive)
    eyes = []
    for sx, tag in ((-1, "L"), (1, "R")):
        e = sphere(f"SM_Forsaken_Eye{tag}", (0.032 * sx, -0.392, 1.625), (0.012, 0.010, 0.012), EYE, seg=16, rings=12)
        eyes.append(e)

    # ears — small pointed human ears close to head
    ears = []
    for sx, tag in ((-1, "L"), (1, "R")):
        ear = sphere(f"SM_Forsaken_Ear{tag}", (0.095 * sx, -0.285, 1.615), (0.018, 0.012, 0.028), SKIN_D, seg=16, rings=12)
        # taper tip by scaling upper via shapeless limb tip
        tip = limb(f"SM_Forsaken_EarTip{tag}", (0.100 * sx, -0.280, 1.640), (0.112 * sx, -0.270, 1.665), 0.010, 0.0015, SKIN_D, verts=8)
        ears.extend([ear, tip])

    # fangs
    fangs = []
    for sx, tag in ((-1, "L"), (1, "R")):
        f = limb(f"SM_Forsaken_Fang{tag}", (0.012 * sx, -0.405, 1.555), (0.012 * sx, -0.412, 1.535), 0.004, 0.001, BONE, verts=6)
        fangs.append(f)

    # stitch surface details (shallow cylinders — not mesh seams)
    stitches = []
    # chin vertical stitches
    for i, z in enumerate([1.545, 1.535, 1.525, 1.515]):
        s = limb(f"SM_Forsaken_StitchChin{i}", (0.0, -0.405, z + 0.006), (0.0, -0.405, z - 0.006), 0.0022, 0.0022, STITCH, verts=6)
        stitches.append(s)
    # left cheek diagonal
    for i in range(4):
        t = i / 3
        a = Vector((-0.045, -0.390, 1.575 - t * 0.04))
        b = a + Vector((-0.012, -0.008, -0.012))
        stitches.append(limb(f"SM_Forsaken_StitchL{i}", a, b, 0.002, 0.002, STITCH, verts=6))
    # right cheek small cross
    c = Vector((0.05, -0.388, 1.560))
    stitches.append(limb("SM_Forsaken_StitchRX", c + Vector((-0.008, 0, 0)), c + Vector((0.008, 0, 0)), 0.002, 0.002, STITCH, verts=6))
    stitches.append(limb("SM_Forsaken_StitchRY", c + Vector((0, 0, -0.008)), c + Vector((0, 0, 0.008)), 0.002, 0.002, STITCH, verts=6))

    # brows
    brows = []
    for sx, tag in ((-1, "L"), (1, "R")):
        b = box(f"SM_Forsaken_Brow{tag}", (0.028 * sx, -0.400, 1.648), (0.028, 0.006, 0.006), BROW, rot=(math.radians(-8), 0, math.radians(-12 * sx)), bevel=0.003)
        brows.append(b)

    # hair cap — must cover crown
    hair_parts = []
    cap = sphere("SM_Forsaken_HairCap", (0.0, -0.295, 1.655), (0.100, 0.108, 0.095), HAIR, seg=36, rings=24)
    hair_parts.append(cap)
    # jagged bangs
    for i, x in enumerate([-0.055, -0.035, -0.015, 0.015, 0.035, 0.055]):
        tip_y = -0.42 - (0.01 if i in (1, 4) else 0.0)
        bang = limb(f"SM_Forsaken_Bang{i}", (x, -0.34, 1.690), (x * 1.05, tip_y, 1.600), 0.014, 0.004, HAIR, verts=8)
        hair_parts.append(bang)
    # crown spikes
    for i, (x, y) in enumerate([(-0.03, -0.26), (0.0, -0.24), (0.03, -0.26), (-0.05, -0.30), (0.05, -0.30)]):
        sp = limb(f"SM_Forsaken_HairSpike{i}", (x, y, 1.72), (x * 1.2, y - 0.02, 1.80), 0.012, 0.002, HAIR, verts=7)
        hair_parts.append(sp)
    # sideburns
    for sx, tag in ((-1, "L"), (1, "R")):
        sb = limb(f"SM_Forsaken_Sideburn{tag}", (0.085 * sx, -0.32, 1.62), (0.095 * sx, -0.36, 1.55), 0.016, 0.008, HAIR, verts=8)
        hair_parts.append(sb)

    # neck continuous ring for body join
    neck = tube(
        "SM_Forsaken_Neck",
        [(0, -0.20, 1.48), (0, -0.24, 1.53), (0, -0.28, 1.575)],
        [(0.052, 0.046), (0.045, 0.040), (0.040, 0.036)],
        SKIN_D,
        seg=24,
        subsurf=1,
    )

    # join head group (except eyes stay separate for emissive clarity — still part of export)
    deselect_all()
    for o in [head, neck] + ears + fangs + stitches + brows + hair_parts:
        o.select_set(True)
    head_joined = join_selected("SM_Forsaken_HeadAssembly", SKIN)
    # re-assign hair/bone materials roughly by selecting? keep single skin for joined; eyes separate
    # Better: don't join hair into skin — re-join more carefully
    # Undo join approach: export as multi-mesh selection instead.
    # Recreate: delete joined and keep separate named meshes under collection.
    # Actually join mixed materials loses assignment per-slot if single material. Keep parts separate for materials.
    # Separate again by undoing — simplest: don't join; just tag them.

    # If join happened, materials collapsed — rebuild head parts without joining for GLB multi-material.
    # Remove joined object and rebuild quickly? Too heavy.
    # Alternative: keep join for topology continuity of skull only; hair/eyes/stitches separate.

    # Fix: delete head_joined if it absorbed everything, rebuild from scratch with skull-only join.
    # Detect:
    return {
        "skull": head_joined if head_joined else head,
        "eyes": eyes,
        "neck_ring": {"center": (0.0, -0.28, 1.575), "radius": 0.038},
        "hat_anchor": (0.0, -0.295, 1.755),
        "hat_radius": 0.11,
        "glasses_nose": (0.0, -0.405, 1.615),
        "glasses_ear_L": (-0.095, -0.300, 1.615),
        "glasses_ear_R": (0.095, -0.300, 1.615),
    }


# The join above merges materials poorly. Rebuild head without joining mixed mats.
def clear_meshes():
    deselect_all()
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)


def build_head_parts():
    """Return list of mesh objects for head export + anchor dict."""
    center = Vector((0.0, -0.30, 1.615))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=36, radius=1.0, location=center)
    head = bpy.context.object
    head.name = "SM_Forsaken_Head"
    head.scale = (0.092, 0.100, 0.118)
    apply_all(head)

    bm = bmesh.new()
    bm.from_mesh(head.data)
    bm.verts.ensure_lookup_table()

    def push(local_dir, strength, falloff, origin_offset=Vector((0, 0, 0)), axis_scale=Vector((1, 1, 1))):
        origin = center + origin_offset
        for v in bm.verts:
            d = v.co - origin
            ad = Vector((d.x / max(axis_scale.x, 1e-6), d.y / max(axis_scale.y, 1e-6), d.z / max(axis_scale.z, 1e-6)))
            dist = ad.length
            if dist < 1e-8:
                continue
            w = math.exp(-(dist * dist) / (2 * falloff * falloff))
            v.co += local_dir.normalized() * (strength * w)

    push(Vector((1, 0, 0)), 0.012, 0.07, Vector((0.04, -0.02, -0.02)), Vector((0.6, 1.0, 0.8)))
    push(Vector((-1, 0, 0)), 0.012, 0.07, Vector((-0.04, -0.02, -0.02)), Vector((0.6, 1.0, 0.8)))
    push(Vector((0, 0, -1)), 0.022, 0.08, Vector((0, -0.02, -0.08)), Vector((1.0, 1.0, 0.7)))
    push(Vector((0, -1, 0)), 0.02, 0.09, Vector((0, -0.06, -0.01)), Vector((1.1, 0.7, 1.0)))
    push(Vector((0, -1, 0.35)), 0.016, 0.045, Vector((0, -0.07, 0.035)), Vector((1.2, 0.6, 0.5)))
    for sx in (-1, 1):
        push(Vector((0, 1, -0.1)), 0.024, 0.028, Vector((0.032 * sx, -0.085, 0.01)), Vector((0.55, 0.45, 0.55)))
        push(Vector((0.4 * sx, -0.6, 0.1)), 0.012, 0.035, Vector((0.055 * sx, -0.06, -0.01)), Vector((0.6, 0.6, 0.6)))
    push(Vector((0, -1, 0)), 0.02, 0.03, Vector((0, -0.095, 0.0)), Vector((0.35, 0.5, 0.7)))
    push(Vector((0, -1, -0.4)), 0.014, 0.022, Vector((0, -0.11, -0.025)), Vector((0.4, 0.4, 0.4)))
    push(Vector((0, 1, 0)), 0.01, 0.03, Vector((0, -0.09, -0.055)), Vector((0.8, 0.5, 0.4)))
    push(Vector((0, -1, 0)), 0.007, 0.02, Vector((0, -0.105, -0.05)), Vector((0.7, 0.4, 0.3)))
    push(Vector((0, 0, -1)), 0.01, 0.05, Vector((0, -0.04, -0.09)), Vector((1.0, 0.8, 0.5)))
    for sx in (-1, 1):
        push(Vector((1 * sx, 0.2, 0)), 0.008, 0.025, Vector((0.085 * sx, 0.0, 0.0)), Vector((0.4, 0.6, 0.6)))
    push(Vector((0, 0, 1)), 0.012, 0.06, Vector((0, 0.02, 0.08)), Vector((1.0, 1.0, 0.6)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(head.data)
    bm.free()
    finish(head, SKIN)

    parts = [head]
    neck = tube(
        "SM_Forsaken_Neck",
        [(0, -0.20, 1.48), (0, -0.24, 1.53), (0, -0.28, 1.575)],
        [(0.052, 0.046), (0.045, 0.040), (0.040, 0.036)],
        SKIN_D,
        seg=24,
        subsurf=1,
    )
    parts.append(neck)

    for sx, tag in ((-1, "L"), (1, "R")):
        parts.append(sphere(f"SM_Forsaken_Eye{tag}", (0.032 * sx, -0.392, 1.625), (0.012, 0.010, 0.012), EYE, seg=16, rings=12))
        parts.append(sphere(f"SM_Forsaken_Ear{tag}", (0.095 * sx, -0.285, 1.615), (0.018, 0.012, 0.028), SKIN_D, seg=16, rings=12))
        parts.append(limb(f"SM_Forsaken_EarTip{tag}", (0.100 * sx, -0.280, 1.640), (0.112 * sx, -0.270, 1.665), 0.010, 0.0015, SKIN_D, verts=8))
        parts.append(limb(f"SM_Forsaken_Fang{tag}", (0.012 * sx, -0.405, 1.555), (0.012 * sx, -0.412, 1.535), 0.004, 0.001, BONE, verts=6))
        parts.append(box(f"SM_Forsaken_Brow{tag}", (0.028 * sx, -0.400, 1.648), (0.028, 0.006, 0.006), BROW, rot=(math.radians(-8), 0, math.radians(-12 * sx)), bevel=0.003))
        parts.append(limb(f"SM_Forsaken_Sideburn{tag}", (0.085 * sx, -0.32, 1.62), (0.095 * sx, -0.36, 1.55), 0.016, 0.008, HAIR, verts=8))

    for i, z in enumerate([1.545, 1.535, 1.525, 1.515]):
        parts.append(limb(f"SM_Forsaken_StitchChin{i}", (0.0, -0.405, z + 0.006), (0.0, -0.405, z - 0.006), 0.0022, 0.0022, STITCH, verts=6))
    for i in range(4):
        t = i / 3
        a = Vector((-0.045, -0.390, 1.575 - t * 0.04))
        b = a + Vector((-0.012, -0.008, -0.012))
        parts.append(limb(f"SM_Forsaken_StitchL{i}", a, b, 0.002, 0.002, STITCH, verts=6))
    c = Vector((0.05, -0.388, 1.560))
    parts.append(limb("SM_Forsaken_StitchRX", c + Vector((-0.008, 0, 0)), c + Vector((0.008, 0, 0)), 0.002, 0.002, STITCH, verts=6))
    parts.append(limb("SM_Forsaken_StitchRY", c + Vector((0, 0, -0.008)), c + Vector((0, 0, 0.008)), 0.002, 0.002, STITCH, verts=6))

    parts.append(sphere("SM_Forsaken_HairCap", (0.0, -0.295, 1.655), (0.100, 0.108, 0.095), HAIR, seg=36, rings=24))
    for i, x in enumerate([-0.055, -0.035, -0.015, 0.015, 0.035, 0.055]):
        tip_y = -0.42 - (0.012 if i in (1, 4) else 0.0)
        parts.append(limb(f"SM_Forsaken_Bang{i}", (x, -0.34, 1.690), (x * 1.05, tip_y, 1.600), 0.014, 0.004, HAIR, verts=8))
    for i, (x, y) in enumerate([(-0.03, -0.26), (0.0, -0.24), (0.03, -0.26), (-0.05, -0.30), (0.05, -0.30)]):
        parts.append(limb(f"SM_Forsaken_HairSpike{i}", (x, y, 1.72), (x * 1.2, y - 0.02, 1.80), 0.012, 0.002, HAIR, verts=7))

    anchors = {
        "neck_ring_center": [0.0, -0.28, 1.575],
        "neck_ring_radius_m": 0.038,
        "hat_anchor": [0.0, -0.295, 1.755],
        "hat_radius_m": 0.11,
        "glasses_nose_bridge": [0.0, -0.405, 1.615],
        "glasses_ear_L": [-0.095, -0.300, 1.615],
        "glasses_ear_R": [0.095, -0.300, 1.615],
    }
    return parts, anchors


def build_body_parts():
    parts = []
    # hunched torso tube pelvis->neck
    torso = tube(
        "SM_Forsaken_Torso",
        [
            (0, 0.04, 0.88),
            (0, 0.03, 0.97),
            (0, -0.01, 1.07),
            (0, -0.05, 1.17),
            (0, -0.09, 1.27),
            (0, -0.13, 1.36),
            (0, -0.16, 1.43),
            (0, -0.19, 1.49),
        ],
        [
            (0.125, 0.088),
            (0.145, 0.092),
            (0.110, 0.072),  # waist pinch ~0.22m width
            (0.140, 0.082),
            (0.165, 0.088),
            (0.185, 0.090),  # shoulders ~0.37 half? rx=0.185 -> width 0.37 close to 0.459 with shoulder spheres
            (0.170, 0.080),
            (0.065, 0.055),
        ],
        SKIN,
        seg=28,
        subsurf=1,
    )
    parts.append(torso)

    for s in (-1, 1):
        tag = "L" if s < 0 else "R"
        parts.append(sphere(f"SM_Forsaken_Pec{tag}", (0.08 * s, -0.175, 1.345), (0.065, 0.026, 0.048), SKIN))
        parts.append(sphere(f"SM_Forsaken_Shoulder{tag}", (0.215 * s, -0.16, 1.40), (0.055, 0.05, 0.06), SKIN))
        parts.append(sphere(f"SM_Forsaken_ShoulderBone{tag}", (0.220 * s, -0.15, 1.445), (0.032, 0.03, 0.03), BONE, seg=16, rings=12))
        parts.append(limb(f"SM_Forsaken_ShoulderSpike{tag}", (0.220 * s, -0.14, 1.46), (0.232 * s, -0.12, 1.535), 0.013, 0.002, BONE, verts=8))

    for i, z in enumerate([1.20, 1.26, 1.32]):
        parts.append(torus(f"SM_Forsaken_Rib{i}", (0, -0.075 - (z - 1.20) * 0.3, z), 0.150 - i * 0.004, 0.007, (1.0, 0.55, 1.0), BONE, rot=(math.radians(14), 0, 0)))
    for i in range(7):
        t = i / 6
        z = 1.44 - t * 0.44
        y = 0.030 - t * 0.02
        parts.append(sphere(f"SM_Forsaken_Vertebra{i}", (0, y, z), (0.022, 0.02, 0.018), BONE, seg=12, rings=8))

    def arm(s):
        tag = "L" if s < 0 else "R"
        sh = (0.215 * s, -0.16, 1.40)
        el = (0.27 * s, -0.09, 1.05)
        wr = (0.245 * s, -0.17, 0.74)
        parts.append(
            tube(
                f"SM_Forsaken_Arm{tag}",
                [sh, (0.25 * s, -0.13, 1.24), el, (0.26 * s, -0.13, 0.90), wr],
                [(0.052, 0.05), (0.046, 0.044), (0.033, 0.032), (0.034, 0.032), (0.02, 0.019)],
                SKIN,
                seg=22,
                subsurf=1,
            )
        )
        parts.append(sphere(f"SM_Forsaken_ElbowBone{tag}", el, (0.036, 0.036, 0.036), BONE, seg=14, rings=10))
        # forearm dual bones
        parts.append(limb(f"SM_Forsaken_Radius{tag}", (0.255 * s, -0.11, 1.02), (0.250 * s, -0.16, 0.78), 0.010, 0.008, BONE, verts=8))
        parts.append(limb(f"SM_Forsaken_Ulna{tag}", (0.275 * s, -0.08, 1.02), (0.255 * s, -0.14, 0.78), 0.009, 0.007, BONE, verts=8))
        parts.append(sphere(f"SM_Forsaken_Palm{tag}", (wr[0], wr[1] - 0.01, wr[2] - 0.05), (0.046, 0.024, 0.06), SKIN_D))
        for i, dx in enumerate([-0.032, -0.011, 0.011, 0.032]):
            base = (wr[0] + dx, wr[1] - 0.02, wr[2] - 0.10)
            mid = (wr[0] + dx * 1.5, wr[1] - 0.055, wr[2] - 0.185)
            tip = (wr[0] + dx * 1.6, wr[1] - 0.10, wr[2] - 0.23)
            parts.append(limb(f"SM_Forsaken_Finger{tag}{i}a", base, mid, 0.0095, 0.0065, BONE, verts=8))
            parts.append(limb(f"SM_Forsaken_Finger{tag}{i}b", mid, tip, 0.0065, 0.0015, BONE, verts=8))
        parts.append(
            limb(
                f"SM_Forsaken_Thumb{tag}",
                (wr[0] - 0.045 * s, wr[1] - 0.02, wr[2] - 0.06),
                (wr[0] - 0.07 * s, wr[1] - 0.07, wr[2] - 0.13),
                0.0085,
                0.002,
                BONE,
                verts=8,
            )
        )
        return wr

    def leg(s):
        tag = "L" if s < 0 else "R"
        hip = (0.09 * s, 0.03, 0.94)
        knee = (0.12 * s, -0.02, 0.54)
        ank = (0.11 * s, 0.0, 0.14)
        parts.append(
            tube(
                f"SM_Forsaken_Leg{tag}",
                [hip, (0.105 * s, 0.0, 0.74), knee, (0.115 * s, 0.01, 0.34), ank],
                [(0.068, 0.062), (0.062, 0.056), (0.042, 0.04), (0.04, 0.038), (0.022, 0.02)],
                SKIN,
                seg=22,
                subsurf=1,
            )
        )
        parts.append(sphere(f"SM_Forsaken_KneeBone{tag}", knee, (0.04, 0.04, 0.04), BONE, seg=14, rings=10))
        parts.append(limb(f"SM_Forsaken_Tibia{tag}", (0.105 * s, 0.02, 0.50), (0.108 * s, 0.02, 0.18), 0.012, 0.010, BONE, verts=8))
        parts.append(limb(f"SM_Forsaken_Fibula{tag}", (0.130 * s, -0.02, 0.50), (0.120 * s, -0.01, 0.18), 0.009, 0.007, BONE, verts=8))
        parts.append(sphere(f"SM_Forsaken_Heel{tag}", (ank[0], 0.035, 0.06), (0.038, 0.042, 0.033), BONE, seg=14, rings=10))
        parts.append(limb(f"SM_Forsaken_FootBone{tag}", ank, (ank[0], -0.03, 0.05), 0.022, 0.018, BONE))
        for i, dx in enumerate([-0.027, -0.009, 0.009, 0.027]):
            parts.append(limb(f"SM_Forsaken_Toe{tag}{i}", (ank[0] + dx, -0.02, 0.05), (ank[0] + dx * 1.35, -0.14, 0.032), 0.0095, 0.003, BONE, verts=8))

    wrL = arm(-1)
    wrR = arm(1)
    leg(-1)
    leg(1)

    body_anchors = {
        "necklace": [0.0, -0.20, 1.48],
        "watch_L": [wrL[0], wrL[1], wrL[2]],
        "watch_R": [wrR[0], wrR[1], wrR[2]],
        "ring_R": [wrR[0] + 0.02, wrR[1] - 0.05, wrR[2] - 0.12],
        "belt": [0.0, 0.02, 0.95],
        "bag": [0.18, 0.05, 1.05],
        "main_hand": [wrR[0], wrR[1] - 0.08, wrR[2] - 0.15],
        "off_hand": [wrL[0], wrL[1] - 0.08, wrL[2] - 0.15],
        "wand": [wrR[0], wrR[1] - 0.10, wrR[2] - 0.18],
    }
    return parts, body_anchors


def build_garments():
    coat = []
    top = []
    pants = []
    shoes = []
    # clearance: top +0.015 (+0.020 hump), coat more
    coat.append(
        tube(
            "SM_Garment_Coat_Body",
            [(0, 0.0, 0.90), (0, -0.02, 1.02), (0, -0.05, 1.14), (0, -0.08, 1.26), (0, -0.11, 1.37), (0, -0.14, 1.46), (0, -0.155, 1.50)],
            [(0.175, 0.125), (0.165, 0.115), (0.175, 0.12), (0.195, 0.125), (0.215, 0.130), (0.205, 0.115), (0.190, 0.105)],
            COAT,
            seg=30,
            subsurf=1,
        )
    )
    for i, z in enumerate([1.02, 1.15, 1.28, 1.40]):
        coat.append(torus(f"SM_Garment_Coat_Quilt{i}", (0, -0.03 - (z - 1.02) * 0.28, z), 0.188 + i * 0.004, 0.006, (1.0, 0.66, 1.0), COAT_D, rot=(math.radians(12), 0, 0)))
    coat.append(torus("SM_Garment_Coat_Collar", (0, -0.20, 1.51), 0.095, 0.022, (1.0, 0.75, 1.0), COAT_D, rot=(math.radians(22), 0, 0)))
    coat.append(box("SM_Garment_Coat_Zipper", (0, -0.205, 1.19), (0.007, 0.005, 0.28), METAL, rot=(math.radians(12), 0, 0)))
    for s, tag in ((-1, "L"), (1, "R")):
        coat.append(
            tube(
                f"SM_Garment_Coat_Sleeve{tag}",
                [(0.22 * s, -0.16, 1.40), (0.255 * s, -0.13, 1.24), (0.275 * s, -0.09, 1.05), (0.26 * s, -0.13, 0.90), (0.25 * s, -0.17, 0.77)],
                [(0.062, 0.060), (0.056, 0.054), (0.044, 0.042), (0.042, 0.040), (0.032, 0.030)],
                COAT,
                seg=20,
                subsurf=1,
            )
        )

    top.append(
        tube(
            "SM_Garment_Top_Body",
            [(0, 0.01, 0.92), (0, -0.02, 1.08), (0, -0.06, 1.22), (0, -0.10, 1.34), (0, -0.14, 1.44), (0, -0.17, 1.49)],
            [(0.155, 0.110), (0.145, 0.100), (0.160, 0.105), (0.185, 0.110), (0.195, 0.108), (0.175, 0.095)],
            TOP,
            seg=28,
            subsurf=1,
        )
    )
    for s, tag in ((-1, "L"), (1, "R")):
        top.append(
            tube(
                f"SM_Garment_Top_Sleeve{tag}",
                [(0.21 * s, -0.16, 1.39), (0.24 * s, -0.13, 1.22), (0.26 * s, -0.10, 1.05), (0.25 * s, -0.14, 0.88)],
                [(0.055, 0.052), (0.048, 0.046), (0.038, 0.036), (0.030, 0.028)],
                TOP,
                seg=18,
                subsurf=1,
            )
        )

    pants.append(tube("SM_Garment_Pants_Waist", [(0, 0.03, 0.90), (0, 0.03, 1.02)], [(0.165, 0.115), (0.160, 0.110)], PANTS, seg=26, subsurf=1))
    for s, tag in ((-1, "L"), (1, "R")):
        pants.append(
            tube(
                f"SM_Garment_Pants_Leg{tag}",
                [(0.09 * s, 0.03, 0.94), (0.105 * s, 0.0, 0.74), (0.12 * s, -0.02, 0.54), (0.115 * s, 0.01, 0.34), (0.11 * s, 0.0, 0.16)],
                [(0.078, 0.07), (0.072, 0.064), (0.052, 0.048), (0.048, 0.044), (0.034, 0.03)],
                PANTS,
                seg=20,
                subsurf=1,
            )
        )

    def shoe(s, tag):
        x = 0.11 * s
        shoes.append(box(f"SM_Garment_Shoe{tag}_Sole", (x, -0.045, 0.025), (0.062, 0.145, 0.022), SOLE, bevel=0.012))
        shoes.append(sphere(f"SM_Garment_Shoe{tag}_Toe", (x, -0.15, 0.06), (0.058, 0.06, 0.042), SHOE))
        shoes.append(box(f"SM_Garment_Shoe{tag}_Upper", (x, -0.03, 0.075), (0.05, 0.09, 0.04), SHOE, bevel=0.015))
        shoes.append(box(f"SM_Garment_Shoe{tag}_Heel", (x, 0.06, 0.06), (0.048, 0.035, 0.045), SHOE, bevel=0.012))
        shoes.append(box(f"SM_Garment_Shoe{tag}_Tongue", (x, -0.045, 0.115), (0.028, 0.045, 0.012), SHOE, rot=(math.radians(-20), 0, 0), bevel=0.006))
        for i in range(3):
            y = -0.085 + i * 0.03
            z = 0.105 + i * 0.008
            shoes.append(limb(f"SM_Garment_Shoe{tag}_Lace{i}", (x - 0.03, y, z), (x + 0.03, y, z), 0.004, 0.004, SOLE, verts=6))

    shoe(-1, "L")
    shoe(1, "R")
    return coat, top, pants, shoes


def polycount(objs):
    return sum(len(o.data.polygons) for o in objs if o.type == "MESH")


def export_glb(path, objs):
    deselect_all()
    for o in objs:
        if o and o.name in bpy.data.objects:
            o.select_set(True)
    if not bpy.context.selected_objects:
        raise RuntimeError(f"nothing to export for {path}")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True)
    deselect_all()


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.04, 0.06, 0.05, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55

    def light(name, loc, energy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "DISK"
        ld.size = 2.0
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)
        lo.rotation_euler = (Vector((0, 0, 0.95)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light("Key", (-2.5, -3.5, 3.0), 500)
    light("Rim", (2.5, 2.5, 2.5), 450, (0.6, 0.9, 0.7))
    light("Fill", (2.0, -2.0, 1.2), 200)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.15
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_views(cam, out_dir, prefix, views):
    scene = bpy.context.scene
    for name, loc in views.items():
        cam.location = loc
        cam.rotation_euler = (Vector((0, 0, 0.95)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{prefix}_{name}.png")
        bpy.ops.render.render(write_still=True)


def set_hide(objs, hide):
    for o in objs:
        o.hide_render = hide
        o.hide_viewport = hide


def write_anchors_body(path, face_a, body_a):
    lines = [
        "# 槽位锚点表（body v7）",
        "",
        "坐标系：Y 向上，人物朝向 +Z，原点地面中心，单位米，身高约 1.7。",
        "",
        "| 槽位 | 坐标 (x,y,z) | 备注 |",
        "|---|---|---|",
        f"| 帽子 | {face_a['hat_anchor']} | 头围半径 {face_a['hat_radius_m']} m |",
        f"| 眼镜-鼻梁 | {face_a['glasses_nose_bridge']} | |",
        f"| 眼镜-左耳挂点 | {face_a['glasses_ear_L']} | |",
        f"| 眼镜-右耳挂点 | {face_a['glasses_ear_R']} | |",
        f"| 项链 | {body_a['necklace']} | |",
        f"| 手表（左腕） | {body_a['watch_L']} | |",
        f"| 手表（右腕） | {body_a['watch_R']} | |",
        f"| 戒指（右手） | {body_a['ring_R']} | |",
        f"| 腰带 | {body_a['belt']} | |",
        f"| 包 | {body_a['bag']} | |",
        f"| 主手武器 | {body_a['main_hand']} | |",
        f"| 副手武器 | {body_a['off_hand']} | |",
        f"| 魔杖 | {body_a['wand']} | |",
        f"| 颈部衔接环中心 | {face_a['neck_ring_center']} | 半径 {face_a['neck_ring_radius_m']} m |",
        "",
        "衣服壳间隙口径（相对身体）：上衣约 +0.015（驼峰区 +0.020），外套更大。",
        "",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_anchors_face(path, face_a):
    lines = [
        "# 面部锚点表（face v7）",
        "",
        "坐标系：Y 向上，人物朝向 +Z，原点地面中心，单位米，与身体仓库一致。",
        "",
        "| 槽位 | 坐标 (x,y,z) | 备注 |",
        "|---|---|---|",
        f"| 帽子 | {face_a['hat_anchor']} | 头围半径 {face_a['hat_radius_m']} m |",
        f"| 眼镜-鼻梁 | {face_a['glasses_nose_bridge']} | |",
        f"| 眼镜-左耳挂点 | {face_a['glasses_ear_L']} | |",
        f"| 眼镜-右耳挂点 | {face_a['glasses_ear_R']} | |",
        f"| 颈部衔接环中心 | {face_a['neck_ring_center']} | 半径 {face_a['neck_ring_radius_m']} m |",
        "",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_delivery_notes():
    note = """# v7 交付说明

- 坐标系：Y 向上，朝向 +Z，原点地面中心，单位米，身高约 1.7。
- 原创建参数化网格（Blender 脚本 `blender/build_forsaken_v7.py`），未使用暴雪资产、未贴参考图、未使用 TripoSR/免费僵尸模型。
- 姿势：重度驼背、头低前探、肩内扣、长臂爪手；静态站姿，无骨骼动画。
- 头部：连续头颅网格 + 表面缝线细节；发盖覆盖颅顶；黄绿荧光眼嵌于眼窝。
- 衣服：程序化贴体体积壳（外套/上衣/裤子/鞋）。鞋含鞋底/鞋头/鞋面/鞋跟/鞋舌/鞋带。照片贴图待所有者按拍照规格补拍后另 PR。
- 面数目标：身体 ≤30000，头 ≤15000，每件衣服壳 ≤10000。
"""
    with open(os.path.join(BODY_MODEL, "DELIVERY_NOTES.md"), "w", encoding="utf-8") as f:
        f.write(note)
    with open(os.path.join(FACE_MODEL, "DELIVERY_NOTES.md"), "w", encoding="utf-8") as f:
        f.write(note)


def main():
    # discard unused first head builder leftovers by starting clean
    clear_meshes()
    head_parts, face_a = build_head_parts()
    body_parts, body_a = build_body_parts()
    coat, top, pants, shoes = build_garments()

    body_all = body_parts + head_parts
    body_poly = polycount(body_all)
    head_poly = polycount(head_parts)
    coat_poly = polycount(coat)
    top_poly = polycount(top)
    pants_poly = polycount(pants)
    shoes_poly = polycount(shoes)
    print("POLY body+head", body_poly, "head", head_poly, "coat", coat_poly, "top", top_poly, "pants", pants_poly, "shoes", shoes_poly)

    # If over budget, decimate carefully
    def maybe_decimate(objs, limit, name):
        pc = polycount(objs)
        if pc <= limit:
            return pc
        ratio = max(0.35, min(0.95, (limit * 0.92) / max(pc, 1)))
        print(f"DECIMATE {name} {pc} -> ratio {ratio:.3f}")
        for o in objs:
            if o.type != "MESH":
                continue
            mod = o.modifiers.new("dec", "DECIMATE")
            mod.ratio = ratio
            bpy.context.view_layer.objects.active = o
            deselect_all()
            o.select_set(True)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            o.select_set(False)
        return polycount(objs)

    body_poly = maybe_decimate(body_all, 30000, "body")
    head_poly = maybe_decimate(head_parts, 15000, "head")
    coat_poly = maybe_decimate(coat, 10000, "coat")
    top_poly = maybe_decimate(top, 10000, "top")
    pants_poly = maybe_decimate(pants, 10000, "pants")
    shoes_poly = maybe_decimate(shoes, 10000, "shoes")

    export_glb(os.path.join(BODY_MODEL, "body.glb"), body_all)
    export_glb(os.path.join(BODY_MODEL, "coat.glb"), coat)
    export_glb(os.path.join(BODY_MODEL, "top.glb"), top)
    export_glb(os.path.join(BODY_MODEL, "pants.glb"), pants)
    export_glb(os.path.join(BODY_MODEL, "shoes.glb"), shoes)
    export_glb(os.path.join(FACE_MODEL, "head.glb"), head_parts)

    write_anchors_body(os.path.join(BODY_MODEL, "anchors.md"), face_a, body_a)
    write_anchors_face(os.path.join(FACE_MODEL, "anchors.md"), face_a)
    write_delivery_notes()

    cam = setup_render()
    # dressed renders
    set_hide([], False)
    render_views(
        cam,
        BODY_RENDERS,
        "v7_dressed",
        {"front": (0, -5, 0.95), "side": (5, 0, 0.95), "back": (0, 5, 0.95), "45": (3.5, -3.5, 0.95)},
    )
    # bare body
    set_hide(coat + top + pants + shoes, True)
    render_views(
        cam,
        BODY_RENDERS,
        "v7_bare",
        {"front": (0, -5, 0.95), "side": (5, 0, 0.95), "back": (0, 5, 0.95), "45": (3.5, -3.5, 0.95)},
    )
    # face close-ish ortho slightly closer
    set_hide(body_parts + coat + top + pants + shoes, True)
    set_hide(head_parts, False)
    cam.data.ortho_scale = 0.7
    render_views(
        cam,
        FACE_RENDERS,
        "v7_face",
        {"front": (0, -3, 1.58), "side": (3, 0, 1.58), "45": (2.1, -2.1, 1.58)},
    )

    stats = {
        "poly": {
            "body_with_head": body_poly,
            "head": head_poly,
            "coat": coat_poly,
            "top": top_poly,
            "pants": pants_poly,
            "shoes": shoes_poly,
        },
        "limits": {"body": 30000, "head": 15000, "garment": 10000},
        "pass": {
            "body": body_poly <= 30000,
            "head": head_poly <= 15000,
            "coat": coat_poly <= 10000,
            "top": top_poly <= 10000,
            "pants": pants_poly <= 10000,
            "shoes": shoes_poly <= 10000,
        },
        "anchors_face": face_a,
        "anchors_body": body_a,
    }
    with open(os.path.join(BODY_MODEL, "validation.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    with open(os.path.join(FACE_MODEL, "validation.json"), "w", encoding="utf-8") as f:
        json.dump({"poly_head": head_poly, "pass_head": head_poly <= 15000, "anchors": face_a}, f, ensure_ascii=False, indent=2)
    print("STATS", json.dumps(stats, ensure_ascii=False))
    print("DONE")


if __name__ == "__main__":
    # Remove dead code path builder if present from module load — only main()
    # Clear any accidental objects from defining build_continuous_head during import? It's only defined.
    main()
