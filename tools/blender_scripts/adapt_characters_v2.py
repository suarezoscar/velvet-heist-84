#!/usr/bin/env python3
"""
tools/blender_scripts/adapt_characters_v2.py
Pipeline reproducible del Bloque 2 (Visión 2.0 «Terciopelo y Latón»).

Toma los modelos 3D crudos en assets/models/raw/ai_3d/ (sin sobrescribirlos) y genera:
  - assets/models/diorama_v2/diorama_flashlight.glb (Maglite clásica 1984, sin emisivos)
  - assets/models/diorama_v2/guard_v2.glb (Hunyuan3D-2.1, ≤10.000 tris, 1.82 m, rig mixamorig:)
  - assets/models/diorama_v2/thief_v2.glb (TRELLIS provisional / Hunyuan3D-2.1, ≤10.000 tris, 1.76 m)

Ejecución:
  blender -b -P tools/blender_scripts/adapt_characters_v2.py
"""

import math
import os
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Quaternion, Vector
except ImportError:
    print("Error: ejecutar dentro de Blender (blender -b -P <script.py>).")
    sys.exit(1)

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW_AI_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "raw", "ai_3d")
ANIM_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "raw", "animations")
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "diorama_v2")
os.makedirs(OUT_DIR, exist_ok=True)

MIXAMO_ANIMS: Dict[str, str] = {
    "walk": os.path.join(ANIM_DIR, "walk.fbx"),
    "sneak_walk": os.path.join(ANIM_DIR, "sneak_walk.fbx"),
    "tiptoe_walk": os.path.join(ANIM_DIR, "tiptoe_walk.fbx"),
    "crouch_walk": os.path.join(ANIM_DIR, "crouch_walk.fbx"),
    "cover_idle": os.path.join(ANIM_DIR, "cover_idle.fbx"),
}


def empty_scene() -> None:
    bpy.ops.wm.read_homefile(use_empty=True)


def make_obj_active(obj: bpy.types.Object, select_also: Optional[List[bpy.types.Object]] = None) -> None:
    for o in bpy.context.scene.objects:
        o.select_set(False)
    if select_also:
        for s in select_also:
            s.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def create_material(name: str, base_color: Tuple[float, float, float, float], metallic: float, roughness: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def build_flashlight_glb() -> None:
    """Genera una linterna Maglite clásica de 1984 (0.26 m, apunta a +Y Blender = -Z Godot)."""
    empty_scene()
    scene = bpy.context.scene
    mat_body = create_material("Maglite_Anodized", (0.045, 0.048, 0.056, 1.0), 0.72, 0.38)
    mat_brass = create_material("Maglite_Brass", (0.76, 0.56, 0.24, 1.0), 0.90, 0.28)
    mat_lens = create_material("Maglite_Lens", (0.98, 0.88, 0.68, 1.0), 0.0, 0.08)

    bm = bmesh.new()
    segs = 18
    rings = [
        (-0.13, 0.017, 0),
        (-0.125, 0.020, 0),
        (0.055, 0.020, 0),
        (0.068, 0.028, 1),
        (0.078, 0.032, 1),
        (0.122, 0.032, 0),
        (0.130, 0.029, 0),
    ]
    ring_verts = []
    for y_pos, radius, _ in rings:
        verts = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            verts.append(bm.verts.new((math.cos(ang) * radius, y_pos, math.sin(ang) * radius)))
        ring_verts.append(verts)

    for r_idx in range(len(rings) - 1):
        mat_i = rings[r_idx][2]
        v0 = ring_verts[r_idx]
        v1 = ring_verts[r_idx + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((v0[i], v0[ni], v1[ni], v1[i]))
            f.material_index = mat_i
            f.smooth = True

    f_back = bm.faces.new(list(reversed(ring_verts[0])))
    f_back.material_index = 0
    f_back.smooth = False
    f_front = bm.faces.new(ring_verts[-1])
    f_front.material_index = 2
    f_front.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Flashlight_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.materials.append(mat_body)
    mesh.materials.append(mat_brass)
    mesh.materials.append(mat_lens)

    obj = bpy.data.objects.new("Flashlight_Mesh", mesh)
    scene.collection.objects.link(obj)
    out_path = os.path.join(OUT_DIR, "diorama_flashlight.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", export_yup=True, export_apply=True)
    tris = sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
    print(f"[Flashlight] Exportada {out_path} ({tris} tris, {os.path.getsize(out_path)} bytes)")


def import_and_prepare_mesh(raw_glb: str, mesh_name: str, mat_name: str, target_h: float, max_tris: int) -> bpy.types.Object:
    bpy.ops.import_scene.gltf(filepath=raw_glb)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No se encontraron mallas en {raw_glb}")

    bpy.context.view_layer.update()
    for m in meshes:
        mat_w = m.matrix_world.copy()
        m.parent = None
        m.matrix_world = mat_w
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

    main_mesh = meshes[0]
    if len(meshes) > 1:
        make_obj_active(main_mesh, meshes[1:])
        bpy.ops.object.join()

    main_mesh.name = mesh_name
    main_mesh.data.name = f"{mesh_name}_Data"

    make_obj_active(main_mesh)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    for slot in main_mesh.material_slots:
        mat = slot.material
        if not mat:
            continue
        mat.name = mat_name
        if mat.use_nodes and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    if "Emission Strength" in node.inputs:
                        node.inputs["Emission Strength"].default_value = 0.0
                    em_col = node.inputs.get("Emission Color")
                    if em_col and em_col.is_linked:
                        for lk in list(em_col.links):
                            mat.node_tree.links.remove(lk)

    tri_count = sum(max(0, len(p.vertices) - 2) for p in main_mesh.data.polygons)
    print(f"[{mesh_name}] Triángulos crudos: {tri_count}")
    if tri_count > max_tris:
        ratio = max(0.08, (max_tris - 250) / float(tri_count))
        mod = main_mesh.modifiers.new("DecimateBudget", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = min(1.0, ratio)
        mod.use_collapse_triangulate = True
        mod.delimit = {"UV"}
        make_obj_active(main_mesh)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        tri_count = sum(max(0, len(p.vertices) - 2) for p in main_mesh.data.polygons)
        print(f"[{mesh_name}] Triángulos tras Decimate (ratio={mod.ratio:.3f}): {tri_count}")

    verts_co = [v.co for v in main_mesh.data.vertices]
    min_z = min(v.z for v in verts_co)
    max_z = max(v.z for v in verts_co)
    s = target_h / max(max_z - min_z, 1e-6)
    main_mesh.scale = (s, s, s)
    make_obj_active(main_mesh)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    verts_co = [v.co for v in main_mesh.data.vertices]
    min_z = min(v.z for v in verts_co)
    torso_pts = [v for v in verts_co if (0.04 * target_h <= v.z <= 0.25 * target_h) or (0.72 * target_h <= v.z <= 0.92 * target_h)]
    if torso_pts:
        cx = 0.5 * (min(v.x for v in torso_pts) + max(v.x for v in torso_pts))
        cy = 0.5 * (min(v.y for v in torso_pts) + max(v.y for v in torso_pts))
    else:
        cx = 0.5 * (min(v.x for v in verts_co) + max(v.x for v in verts_co))
        cy = 0.5 * (min(v.y for v in verts_co) + max(v.y for v in verts_co))

    main_mesh.location = (-cx, -cy, -min_z)
    make_obj_active(main_mesh)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    for p in main_mesh.data.polygons:
        p.use_smooth = True

    return main_mesh


def _find_base_color_image(mesh_obj: bpy.types.Object) -> Optional[bpy.types.Image]:
    for slot in mesh_obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc and bc.is_linked:
                    src = bc.links[0].from_node
                    if src.type == "TEX_IMAGE" and src.image:
                        return src.image
    return None


def _rasterize_triangle(mask: np.ndarray, p0: Tuple[float, float], p1: Tuple[float, float], p2: Tuple[float, float]) -> None:
    h, w = mask.shape
    xs = [p0[0], p1[0], p2[0]]
    ys = [p0[1], p1[1], p2[1]]
    x0 = max(0, int(math.floor(min(xs))))
    x1 = min(w - 1, int(math.ceil(max(xs))))
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(h - 1, int(math.ceil(max(ys))))
    if x0 > x1 or y0 > y1:
        return
    denom = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
    if abs(denom) < 1e-6:
        return
    yy, xx = np.mgrid[y0 : y1 + 1, x0 : x1 + 1]
    a = ((p1[1] - p2[1]) * (xx - p2[0]) + (p2[0] - p1[0]) * (yy - p2[1])) / denom
    b = ((p2[1] - p0[1]) * (xx - p2[0]) + (p0[0] - p2[0]) * (yy - p2[1])) / denom
    c = 1.0 - a - b
    inside = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
    mask[y0 : y1 + 1, x0 : x1 + 1] |= inside


def whiten_thief_gloves(mesh_obj: bpy.types.Object) -> None:
    """Blanquea ambas manos/guantes en la textura UV del Ladrón provisional."""
    img = _find_base_color_image(mesh_obj)
    if img is None:
        return
    me = mesh_obj.data
    if not me.uv_layers:
        return
    uv_data = me.uv_layers.active.data
    verts = me.vertices
    max_abs_x = max(abs(v.co.x) for v in verts)
    thresh_x = 0.715 * max_abs_x

    w, h = img.size[0], img.size[1]
    mask = np.zeros((h, w), dtype=bool)
    glove_polys = 0
    for poly in me.polygons:
        cx = sum(abs(verts[vi].co.x) for vi in poly.vertices) / len(poly.vertices)
        cz = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices)
        if cx >= thresh_x and 1.02 <= cz <= 1.42:
            glove_polys += 1
            uvs = [uv_data[li].uv for li in poly.loop_indices]
            pts = [(uv.x * (w - 1), uv.y * (h - 1)) for uv in uvs]
            for i in range(1, len(pts) - 1):
                _rasterize_triangle(mask, pts[0], pts[i], pts[i + 1])

    dilated = mask.copy()
    for _ in range(3):
        shifted = dilated.copy()
        shifted[1:, :] |= dilated[:-1, :]
        shifted[:-1, :] |= dilated[1:, :]
        shifted[:, 1:] |= dilated[:, :-1]
        shifted[:, :-1] |= dilated[:, 1:]
        dilated = shifted

    pixels = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    pixels[dilated, 0:3] = np.array([0.88, 0.86, 0.83], dtype=np.float32)
    img.pixels[:] = pixels.ravel().tolist()
    img.pack()
    print(f"[Thief] Guantes blanqueados: {glove_polys} caras, {int(dilated.sum())} px.")


def normalize_bone_prefix(arm_obj: bpy.types.Object) -> None:
    for b in arm_obj.data.bones:
        if b.name.startswith("mixamorig1:"):
            b.name = b.name.replace("mixamorig1:", "mixamorig:")


def get_action_fcurves(act: bpy.types.Action) -> Tuple[List[bpy.types.FCurve], Optional[object]]:
    """Devuelve (fcurves, owner_collection_para_remove) compatible con Blender 4 y 5."""
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    return list(cb.fcurves), cb.fcurves
    if hasattr(act, "fcurves"):
        return list(act.fcurves), act.fcurves
    return [], None


def import_mixamo_armature(fbx_path: str) -> bpy.types.Object:
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    new_objs = list(set(bpy.data.objects) - before_objs)
    new_acts = list(set(bpy.data.actions) - before_acts)

    arm_obj = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if arm_obj is None:
        raise RuntimeError(f"No se encontró armature en {fbx_path}")

    for o in new_objs:
        if o != arm_obj:
            bpy.data.objects.remove(o, do_unlink=True)
    for a in new_acts:
        bpy.data.actions.remove(a, do_unlink=True)

    arm_obj.name = "CharacterArmature"
    normalize_bone_prefix(arm_obj)
    make_obj_active(arm_obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return arm_obj


def fit_skeleton_to_character(arm_obj: bpy.types.Object, profile: str) -> None:
    """Ajusta posiciones de huesos mixamorig: preservando orientaciones limpias."""
    make_obj_active(arm_obj)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_obj.data.edit_bones

    if profile == "guard":
        pts = {
            "mixamorig:Hips": (Vector((0.0, 0.08, 0.68)), Vector((0.0, 0.08, 0.80))),
            "mixamorig:Spine": (Vector((0.0, 0.08, 0.80)), Vector((0.0, 0.07, 0.96))),
            "mixamorig:Spine1": (Vector((0.0, 0.07, 0.96)), Vector((0.0, 0.07, 1.12))),
            "mixamorig:Spine2": (Vector((0.0, 0.07, 1.12)), Vector((0.0, 0.06, 1.28))),
            "mixamorig:Neck": (Vector((0.0, 0.06, 1.29)), Vector((0.0, 0.05, 1.38))),
            "mixamorig:Neck1": (Vector((0.0, 0.05, 1.38)), Vector((0.0, 0.04, 1.44))),
            "mixamorig:Head": (Vector((0.0, 0.04, 1.44)), Vector((0.0, 0.03, 1.66))),
            "mixamorig:HeadTop_End": (Vector((0.0, 0.03, 1.66)), Vector((0.0, 0.03, 1.82))),
            "mixamorig:LeftShoulder": (Vector((0.12, 0.07, 1.22)), Vector((0.30, 0.09, 1.20))),
            "mixamorig:LeftArm": (Vector((0.30, 0.09, 1.20)), Vector((0.47, 0.14, 0.93))),
            "mixamorig:LeftForeArm": (Vector((0.47, 0.14, 0.93)), Vector((0.63, -0.09, 0.87))),
            "mixamorig:LeftHand": (Vector((0.63, -0.09, 0.87)), Vector((0.80, -0.22, 0.90))),
            "mixamorig:RightShoulder": (Vector((-0.12, 0.07, 1.22)), Vector((-0.30, 0.09, 1.20))),
            "mixamorig:RightArm": (Vector((-0.30, 0.09, 1.20)), Vector((-0.47, 0.14, 0.93))),
            "mixamorig:RightForeArm": (Vector((-0.47, 0.14, 0.93)), Vector((-0.63, -0.09, 0.87))),
            "mixamorig:RightHand": (Vector((-0.63, -0.09, 0.87)), Vector((-0.80, -0.22, 0.90))),
            "mixamorig:LeftUpLeg": (Vector((0.21, 0.09, 0.66)), Vector((0.26, 0.12, 0.36))),
            "mixamorig:LeftLeg": (Vector((0.26, 0.12, 0.36)), Vector((0.32, 0.09, 0.10))),
            "mixamorig:LeftFoot": (Vector((0.32, 0.09, 0.10)), Vector((0.34, -0.04, 0.02))),
            "mixamorig:LeftToeBase": (Vector((0.34, -0.04, 0.02)), Vector((0.35, -0.13, 0.01))),
            "mixamorig:LeftToe_End": (Vector((0.35, -0.13, 0.01)), Vector((0.35, -0.18, 0.01))),
            "mixamorig:RightUpLeg": (Vector((-0.21, 0.09, 0.66)), Vector((-0.26, 0.12, 0.36))),
            "mixamorig:RightLeg": (Vector((-0.26, 0.12, 0.36)), Vector((-0.32, 0.09, 0.10))),
            "mixamorig:RightFoot": (Vector((-0.32, 0.09, 0.10)), Vector((-0.34, -0.04, 0.02))),
            "mixamorig:RightToeBase": (Vector((-0.34, -0.04, 0.02)), Vector((-0.35, -0.13, 0.01))),
            "mixamorig:RightToe_End": (Vector((-0.35, -0.13, 0.01)), Vector((-0.35, -0.18, 0.01))),
        }
    else:
        pts = {
            "mixamorig:Hips": (Vector((0.0, 0.00, 0.78)), Vector((0.0, 0.00, 0.89))),
            "mixamorig:Spine": (Vector((0.0, 0.00, 0.89)), Vector((0.0, 0.00, 1.03))),
            "mixamorig:Spine1": (Vector((0.0, 0.00, 1.03)), Vector((0.0, 0.00, 1.15))),
            "mixamorig:Spine2": (Vector((0.0, 0.00, 1.15)), Vector((0.0, 0.00, 1.28))),
            "mixamorig:Neck": (Vector((0.0, 0.00, 1.29)), Vector((0.0, 0.00, 1.36))),
            "mixamorig:Neck1": (Vector((0.0, 0.00, 1.36)), Vector((0.0, 0.00, 1.40))),
            "mixamorig:Head": (Vector((0.0, 0.00, 1.40)), Vector((0.0, 0.00, 1.60))),
            "mixamorig:HeadTop_End": (Vector((0.0, 0.00, 1.60)), Vector((0.0, 0.00, 1.76))),
            "mixamorig:LeftShoulder": (Vector((0.08, 0.00, 1.22)), Vector((0.24, 0.00, 1.22))),
            "mixamorig:LeftArm": (Vector((0.24, 0.00, 1.22)), Vector((0.46, 0.01, 1.21))),
            "mixamorig:LeftForeArm": (Vector((0.46, 0.01, 1.21)), Vector((0.68, -0.02, 1.20))),
            "mixamorig:LeftHand": (Vector((0.68, -0.02, 1.20)), Vector((0.83, -0.05, 1.19))),
            "mixamorig:RightShoulder": (Vector((-0.08, 0.00, 1.22)), Vector((-0.24, 0.00, 1.22))),
            "mixamorig:RightArm": (Vector((-0.24, 0.00, 1.22)), Vector((-0.46, 0.01, 1.21))),
            "mixamorig:RightForeArm": (Vector((-0.46, 0.01, 1.21)), Vector((-0.68, -0.02, 1.20))),
            "mixamorig:RightHand": (Vector((-0.68, -0.02, 1.20)), Vector((-0.83, -0.05, 1.19))),
            "mixamorig:LeftUpLeg": (Vector((0.10, 0.00, 0.76)), Vector((0.19, 0.01, 0.42))),
            "mixamorig:LeftLeg": (Vector((0.19, 0.01, 0.42)), Vector((0.28, 0.02, 0.10))),
            "mixamorig:LeftFoot": (Vector((0.28, 0.02, 0.10)), Vector((0.31, -0.07, 0.02))),
            "mixamorig:LeftToeBase": (Vector((0.31, -0.07, 0.02)), Vector((0.33, -0.14, 0.01))),
            "mixamorig:LeftToe_End": (Vector((0.33, -0.14, 0.01)), Vector((0.33, -0.18, 0.01))),
            "mixamorig:RightUpLeg": (Vector((-0.10, 0.00, 0.76)), Vector((-0.19, 0.01, 0.42))),
            "mixamorig:RightLeg": (Vector((-0.19, 0.01, 0.42)), Vector((-0.28, 0.02, 0.10))),
            "mixamorig:RightFoot": (Vector((-0.28, 0.02, 0.10)), Vector((-0.31, -0.07, 0.02))),
            "mixamorig:RightToeBase": (Vector((-0.31, -0.07, 0.02)), Vector((-0.33, -0.14, 0.01))),
            "mixamorig:RightToe_End": (Vector((-0.33, -0.14, 0.01)), Vector((-0.33, -0.18, 0.01))),
        }

    for name, (h, t) in pts.items():
        if name not in eb:
            continue
        b = eb[name]
        b.use_connect = False
        b.head = h
        b.tail = t

    for b in list(eb):
        if any(k in b.name for k in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            eb.remove(b)

    bpy.ops.object.mode_set(mode="OBJECT")


def point_seg_dist(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    denom = ab.length_squared
    if denom < 1e-8:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def allowed_bones_factory(head_z_min: float, head_half_x: float, torso_half_x: float, hip_z_cut: float, arm_z_min: float, segs: List[Tuple[str, Vector, Vector]]):
    def allowed_bones(p: Vector) -> List[Tuple[str, Vector, Vector]]:
        # Cabeza y sombrero rígidos a Head (no tocar hombros ni solapas)
        if p.z >= head_z_min and abs(p.x) <= head_half_x:
            return [s for s in segs if s[0] == "mixamorig:Head"]
        # Brazos claramente separados del torso (|x| > torso_half_x y zona de brazos)
        if abs(p.x) >= torso_half_x and p.z >= arm_z_min:
            side = "Left" if p.x > 0 else "Right"
            return [s for s in segs if side in s[0] and any(k in s[0] for k in ("Arm", "ForeArm", "Hand"))]
        # Piernas (bajo el borde inferior de la chaqueta/entrepierna)
        if p.z < hip_z_cut:
            side = "Left" if p.x >= 0 else "Right"
            return [s for s in segs if side in s[0] and any(k in s[0] for k in ("UpLeg", "Leg", "Foot", "Toe"))]
        # Torso, cinturón y solapas
        return [s for s in segs if any(k in s[0] for k in ("Hips", "Spine", "Neck", "Shoulder"))]

    return allowed_bones


def assign_smooth_anatomical_weights(
    mesh_obj: bpy.types.Object,
    arm_obj: bpy.types.Object,
    head_z_min: float,
    head_half_x: float,
    torso_half_x: float,
    hip_z_cut: float,
    arm_z_min: float,
) -> None:
    """Pesos suaves por afinidad anatómica (funciona impecable en mallas AI sólidas no-manifold)."""
    mesh_obj.vertex_groups.clear()
    make_obj_active(arm_obj, [mesh_obj])
    bpy.ops.object.parent_set(type="ARMATURE")

    segs: List[Tuple[str, Vector, Vector]] = []
    vgs: Dict[str, bpy.types.VertexGroup] = {}
    for b in arm_obj.data.bones:
        if "End" in b.name:
            continue
        segs.append((b.name, arm_obj.matrix_world @ b.head_local, arm_obj.matrix_world @ b.tail_local))
        vgs[b.name] = mesh_obj.vertex_groups.new(name=b.name)

    allowed_bones = allowed_bones_factory(head_z_min, head_half_x, torso_half_x, hip_z_cut, arm_z_min, segs)

    for v in mesh_obj.data.vertices:
        p = mesh_obj.matrix_world @ v.co
        cands = allowed_bones(p)
        if not cands:
            cands = segs
        if len(cands) == 1:
            vgs[cands[0][0]].add([v.index], 1.0, "REPLACE")
            continue
        dists = sorted(((point_seg_dist(p, a, b), name) for name, a, b in cands), key=lambda x: x[0])
        top = dists[:3]
        raw_w = [1.0 / ((d + 0.035) ** 2.4) for d, _ in top]
        s_w = sum(raw_w)
        for (_, name), w in zip(top, raw_w):
            val = w / s_w
            if val >= 0.02:
                vgs[name].add([v.index], val, "REPLACE")

    # Sin vertex_group_smooth: los pesos dependen solo de p (posición 3D),
    # garantizando 0 grietas entre vértices duplicados en costuras UV.
    print(f"[{mesh_obj.name}] Pesos suaves anatómicos aplicados ({len(mesh_obj.data.vertices)} verts).")


def _align_pose_bone_to_dir(arm_obj: bpy.types.Object, bone_name: str, target_dir: Vector) -> None:
    pb = arm_obj.pose.bones.get(bone_name)
    if not pb:
        return
    bpy.context.view_layer.update()
    cur_dir = (pb.tail - pb.head).normalized()
    tgt = target_dir.normalized()
    rot_q = cur_dir.rotation_difference(tgt)
    world_mat = pb.matrix.copy()
    new_rot = (rot_q.to_matrix() @ world_mat.to_3x3()).to_4x4()
    new_rot.translation = world_mat.translation
    pb.matrix = new_rot
    bpy.context.view_layer.update()


def normalize_guard_to_tpose(mesh_obj: bpy.types.Object, arm_obj: bpy.types.Object) -> None:
    """Lleva los brazos doblados en W del Guardia a Pose T sin tocar la cadera."""
    make_obj_active(arm_obj)
    bpy.ops.object.mode_set(mode="POSE")
    for b in arm_obj.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        b.location = Vector((0.0, 0.0, 0.0))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:LeftArm", Vector((1.0, 0.0, 0.0)))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:LeftForeArm", Vector((1.0, 0.0, 0.0)))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:LeftHand", Vector((1.0, 0.0, 0.0)))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:RightArm", Vector((-1.0, 0.0, 0.0)))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:RightForeArm", Vector((-1.0, 0.0, 0.0)))
    _align_pose_bone_to_dir(arm_obj, "mixamorig:RightHand", Vector((-1.0, 0.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")

    # Aplicar deformación Armature sobre una copia temporal del transform actual
    arm_mod = next((m for m in mesh_obj.modifiers if m.type == "ARMATURE"), None)
    if arm_mod:
        make_obj_active(mesh_obj)
        bpy.ops.object.modifier_apply(modifier=arm_mod.name)

    make_obj_active(arm_obj)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    new_mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    new_mod.object = arm_obj
    bpy.context.view_layer.update()
    vs = [mesh_obj.matrix_world @ v.co for v in mesh_obj.data.vertices]
    print(f"[Guard] Tras Pose T: Z=[{min(v.z for v in vs):.3f}, {max(v.z for v in vs):.3f}]")


def strip_missing_bone_fcurves(act: bpy.types.Action, valid_bones: set) -> None:
    fcurves, coll = get_action_fcurves(act)
    if coll is None:
        return
    to_remove = []
    for fc in fcurves:
        if 'pose.bones["' in fc.data_path:
            bname = fc.data_path.split('pose.bones["', 1)[1].split('"]', 1)[0]
            if bname not in valid_bones:
                to_remove.append(fc)
    for fc in to_remove:
        coll.remove(fc)


def make_action_inplace_and_scaled(act: bpy.types.Action, loc_scale: float) -> None:
    """Reescala bote vertical de Hips y elimina traslación horizontal para bucles in-place."""
    fcurves, _ = get_action_fcurves(act)
    for fc in fcurves:
        if "mixamorig:Hips" in fc.data_path and fc.data_path.endswith(".location"):
            base = fc.keyframe_points[0].co[1]
            if fc.array_index in (0, 2):  # X/Z horizontal
                for kp in fc.keyframe_points:
                    kp.co[1] = 0.0
                    kp.handle_left[1] = 0.0
                    kp.handle_right[1] = 0.0
            else:  # Y vertical en Mixamo
                for kp in fc.keyframe_points:
                    v = (kp.co[1] - base) * loc_scale
                    kp.co[1] = v
                    kp.handle_left[1] = v
                    kp.handle_right[1] = v
        elif fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points:
                kp.co[1] *= loc_scale
                kp.handle_left[1] *= loc_scale
                kp.handle_right[1] *= loc_scale


def add_world_pose_loop(
    arm_obj: bpy.types.Object,
    name: str,
    bone_dirs: Dict[str, Vector],
    breath_amp: float = 0.025,
    frames: int = 60,
    hip_drop: float = 0.0,
) -> None:
    """Crea un bucle natural (idle / crouch_idle) orientando huesos en espacio del personaje."""
    act = bpy.data.actions.new(name=name)
    prev_use_nla = arm_obj.animation_data.use_nla
    arm_obj.animation_data.use_nla = False
    arm_obj.animation_data.action = act
    for b in arm_obj.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        b.location = Vector((0.0, 0.0, 0.0))
    bpy.context.view_layer.update()

    # Calcular cuaterniones base alineando cada hueso en orden padre->hijo
    make_obj_active(arm_obj)
    bpy.ops.object.mode_set(mode="POSE")
    for bname, target_dir in bone_dirs.items():
        _align_pose_bone_to_dir(arm_obj, bname, target_dir)
    base_quats = {b.name: b.rotation_quaternion.copy() for b in arm_obj.pose.bones}
    bpy.ops.object.mode_set(mode="OBJECT")

    key_frames = (1, frames // 4, frames // 2, (3 * frames) // 4, frames)
    for f in key_frames:
        phase = (f - 1) / float(max(frames - 1, 1)) * 2.0 * math.pi
        wave = math.sin(phase)
        for bname, q0 in base_quats.items():
            pb = arm_obj.pose.bones.get(bname)
            if not pb:
                continue
            q = q0.copy()
            if bname in ("mixamorig:Spine1", "mixamorig:Spine2"):
                q = q @ Euler((wave * breath_amp, 0.0, 0.0), "XYZ").to_quaternion()
            elif bname == "mixamorig:Head":
                q = q @ Euler((-wave * breath_amp * 0.45, 0.0, 0.0), "XYZ").to_quaternion()
            pb.rotation_quaternion = q
            pb.keyframe_insert(data_path="rotation_quaternion", frame=f)
            if bname == "mixamorig:Hips":
                pb.location = Vector((0.0, 0.0, -hip_drop + wave * 0.008))
                pb.keyframe_insert(data_path="location", frame=f)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, act)
    strip.action_frame_end = frames
    arm_obj.animation_data.action = None
    arm_obj.animation_data.use_nla = prev_use_nla


def attach_mixamo_animations(arm_obj: bpy.types.Object, profile: str, arm_scale: float) -> None:
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    valid_bones = {b.name for b in arm_obj.data.bones}

    for anim_name, fbx_path in MIXAMO_ANIMS.items():
        if not os.path.exists(fbx_path):
            continue
        before_objs = set(bpy.data.objects)
        before_acts = set(bpy.data.actions)
        bpy.ops.import_scene.fbx(filepath=fbx_path)
        new_objs = list(set(bpy.data.objects) - before_objs)
        new_acts = list(set(bpy.data.actions) - before_acts)

        for act in new_acts:
            act.name = anim_name
            strip_missing_bone_fcurves(act, valid_bones)
            make_action_inplace_and_scaled(act, 0.01 * arm_scale)
            track = arm_obj.animation_data.nla_tracks.new()
            track.name = anim_name
            track.strips.new(anim_name, 1, act)
            print(f"  + Anim Mixamo '{anim_name}' adjuntada ({int(act.frame_range[0])}..{int(act.frame_range[1])})")

        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)

    # Poses idle y crouch_idle en espacio del personaje (Z arriba, -Y frente, +X izquierda)
    # Incluir TODOS los huesos clave para evitar contaminación de rotaciones previas
    if profile == "guard":
        idle_dirs = {
            "mixamorig:Hips": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Spine": Vector((0.0, -0.02, 1.0)),
            "mixamorig:Spine1": Vector((0.0, -0.02, 1.0)),
            "mixamorig:Spine2": Vector((0.0, -0.01, 1.0)),
            "mixamorig:Neck": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Neck1": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Head": Vector((0.0, -0.02, 1.0)),
            "mixamorig:LeftArm": Vector((0.36, -0.02, -0.93)),
            "mixamorig:LeftForeArm": Vector((0.20, -0.25, -0.95)),
            "mixamorig:LeftHand": Vector((0.12, -0.28, -0.95)),
            "mixamorig:RightArm": Vector((-0.34, -0.18, -0.92)),
            "mixamorig:RightForeArm": Vector((-0.10, -0.95, 0.28)),  # sujetando linterna al frente
            "mixamorig:RightHand": Vector((0.0, -0.96, 0.26)),
            "mixamorig:LeftUpLeg": Vector((0.08, 0.0, -1.0)),
            "mixamorig:LeftLeg": Vector((0.06, 0.03, -1.0)),
            "mixamorig:RightUpLeg": Vector((-0.08, 0.0, -1.0)),
            "mixamorig:RightLeg": Vector((-0.06, 0.03, -1.0)),
        }
        crouch_dirs = dict(idle_dirs)
        crouch_dirs.update({
            "mixamorig:Spine": Vector((0.0, -0.22, 0.97)),
            "mixamorig:Spine1": Vector((0.0, -0.26, 0.96)),
            "mixamorig:LeftUpLeg": Vector((0.10, -0.42, -0.90)),
            "mixamorig:LeftLeg": Vector((0.06, 0.34, -0.94)),
            "mixamorig:RightUpLeg": Vector((-0.10, -0.42, -0.90)),
            "mixamorig:RightLeg": Vector((-0.06, 0.34, -0.94)),
        })
        add_world_pose_loop(arm_obj, "idle", idle_dirs, breath_amp=0.020, frames=60, hip_drop=0.0)
        add_world_pose_loop(arm_obj, "crouch_idle", crouch_dirs, breath_amp=0.028, frames=48, hip_drop=0.14)
    else:
        idle_dirs = {
            "mixamorig:Hips": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Spine": Vector((0.0, -0.02, 1.0)),
            "mixamorig:Spine1": Vector((0.0, -0.02, 1.0)),
            "mixamorig:Spine2": Vector((0.0, -0.01, 1.0)),
            "mixamorig:Neck": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Neck1": Vector((0.0, 0.0, 1.0)),
            "mixamorig:Head": Vector((0.0, -0.02, 1.0)),
            "mixamorig:LeftArm": Vector((0.20, 0.02, -0.98)),
            "mixamorig:LeftForeArm": Vector((0.12, -0.26, -0.96)),
            "mixamorig:LeftHand": Vector((0.06, -0.28, -0.96)),
            "mixamorig:RightArm": Vector((-0.20, 0.02, -0.98)),
            "mixamorig:RightForeArm": Vector((-0.12, -0.26, -0.96)),
            "mixamorig:RightHand": Vector((-0.06, -0.28, -0.96)),
            "mixamorig:LeftUpLeg": Vector((0.08, 0.0, -1.0)),
            "mixamorig:LeftLeg": Vector((0.06, 0.02, -1.0)),
            "mixamorig:RightUpLeg": Vector((-0.08, 0.0, -1.0)),
            "mixamorig:RightLeg": Vector((-0.06, 0.02, -1.0)),
        }
        crouch_dirs = dict(idle_dirs)
        crouch_dirs.update({
            "mixamorig:Spine": Vector((0.0, -0.32, 0.94)),
            "mixamorig:Spine1": Vector((0.0, -0.38, 0.92)),
            "mixamorig:LeftArm": Vector((0.28, -0.26, -0.92)),
            "mixamorig:LeftForeArm": Vector((0.12, -0.66, -0.74)),
            "mixamorig:RightArm": Vector((-0.28, -0.26, -0.92)),
            "mixamorig:RightForeArm": Vector((-0.12, -0.66, -0.74)),
            "mixamorig:LeftUpLeg": Vector((0.10, -0.60, -0.79)),
            "mixamorig:LeftLeg": Vector((0.06, 0.46, -0.88)),
            "mixamorig:RightUpLeg": Vector((-0.10, -0.60, -0.79)),
            "mixamorig:RightLeg": Vector((-0.06, 0.46, -0.88)),
        })
        add_world_pose_loop(arm_obj, "idle", idle_dirs, breath_amp=0.022, frames=60, hip_drop=0.0)
        add_world_pose_loop(arm_obj, "crouch_idle", crouch_dirs, breath_amp=0.032, frames=48, hip_drop=0.22)

    walk_act = bpy.data.actions.get("walk")
    if walk_act:
        run_act = walk_act.copy()
        run_act.name = "run"
        fcurves, _ = get_action_fcurves(run_act)
        for fc in fcurves:
            if "mixamorig:Spine1" in fc.data_path and fc.data_path.endswith(".rotation_quaternion"):
                if fc.array_index == 1:
                    for kp in fc.keyframe_points:
                        kp.co[1] += 0.10
                        kp.handle_left[1] = kp.co[1]
                        kp.handle_right[1] = kp.co[1]
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = "run"
        strip = track.strips.new("run", 1, run_act)
        strip.scale = 0.68
        print("  + Anim 'run' derivada de 'walk'")


def build_character(
    profile: str,
    raw_glb: str,
    out_glb: str,
    target_h: float,
    max_tris: int,
    head_z_min: float,
    head_half_x: float,
    torso_half_x: float,
    hip_z_cut: float,
    arm_z_min: float,
    whiten_gloves: bool,
) -> None:
    print(f"\n================ {profile.upper()} ================")
    empty_scene()
    mesh_name = "Guard_Mesh" if profile == "guard" else "Thief_Mesh"
    mat_name = "Guard_PBR" if profile == "guard" else "Thief_PBR"

    mesh_obj = import_and_prepare_mesh(raw_glb, mesh_name, mat_name, target_h, max_tris)
    if whiten_gloves:
        whiten_thief_gloves(mesh_obj)

    arm_obj = import_mixamo_armature(os.path.join(ANIM_DIR, "walk.fbx"))
    fit_skeleton_to_character(arm_obj, profile)
    assign_smooth_anatomical_weights(mesh_obj, arm_obj, head_z_min, head_half_x, torso_half_x, hip_z_cut, arm_z_min)

    if profile == "guard":
        normalize_guard_to_tpose(mesh_obj, arm_obj)

    # Confirmar pies en Z=0 antes de exportar
    bpy.context.view_layer.update()
    vs = [mesh_obj.matrix_world @ v.co for v in mesh_obj.data.vertices]
    print(f"[{profile}] Rest bbox Z=[{min(v.z for v in vs):.3f}, {max(v.z for v in vs):.3f}]")

    attach_mixamo_animations(arm_obj, profile, arm_scale=target_h / 1.80)

    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_def_bones=True,
        export_image_format="JPEG",
        export_jpeg_quality=88,
    )
    tris = sum(max(0, len(p.vertices) - 2) for p in mesh_obj.data.polygons)
    print(f"[{profile}] Exportado {out_glb} ({tris} tris, {os.path.getsize(out_glb)/(1024*1024):.2f} MB)")


def main() -> None:
    build_flashlight_glb()
    build_character(
        profile="guard",
        raw_glb=os.path.join(RAW_AI_DIR, "guard_hunyuan21_raw.glb"),
        out_glb=os.path.join(OUT_DIR, "guard_v2.glb"),
        target_h=1.82,
        max_tris=9600,
        head_z_min=1.42,
        head_half_x=0.22,
        torso_half_x=0.31,
        hip_z_cut=0.58,
        arm_z_min=0.70,
        whiten_gloves=False,
    )
    build_character(
        profile="thief",
        raw_glb=os.path.join(RAW_AI_DIR, "thief_trellis_raw.glb"),
        out_glb=os.path.join(OUT_DIR, "thief_v2.glb"),
        target_h=1.76,
        max_tris=9800,
        head_z_min=1.37,
        head_half_x=0.22,
        torso_half_x=0.27,
        hip_z_cut=0.68,
        arm_z_min=1.08,
        whiten_gloves=True,
    )


if __name__ == "__main__":
    main()
