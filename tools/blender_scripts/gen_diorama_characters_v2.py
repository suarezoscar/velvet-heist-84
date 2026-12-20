#!/usr/bin/env python3
"""Genera los dos personajes estilizados «Terciopelo y Latón» (Hito 2, Visión 2.0):
- thief_velvet.glb  (1.76 m, pivote bottom_center, frente +Y Blender = -Z Godot)
- guard_velvet.glb  (1.82 m, pivote bottom_center, frente +Y Blender = -Z Godot)

Estilo: figurita de diorama elegante con rostro minimalista bajo el ala del fedora
o la visera de la gorra (sin ojos detallados), uniones esféricas suaves, materiales
PBR ricos sin sheen lavado y cero emisivos. Armature humanoide con animaciones en
ciclo exportadas como NLA tracks compatibles con Godot 4.7.

Convención de huesos verticales (head arriba -> tail abajo, roll=0):
  eje +X local = +X mundo (derecha)
  rx > 0 => gira extremo inferior hacia +Y mundo (DELANTE)
  rx < 0 => gira extremo inferior hacia -Y mundo (ATRÁS)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_DIR = ROOT / "assets" / "models" / "diorama_v2"


def parse_out_dir() -> Path:
    if "--out-dir" in sys.argv:
        idx = sys.argv.index("--out-dir")
        if idx + 1 < len(sys.argv):
            return Path(sys.argv[idx + 1]).resolve()
    return DEFAULT_OUT_DIR


def hex_rgba(value: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    c = value.lstrip("#")
    def s2l(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (s2l(int(c[0:2], 16) / 255.0), s2l(int(c[2:4], 16) / 255.0), s2l(int(c[4:6], 16) / 255.0), alpha)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    color_hex: str,
    roughness: float = 0.58,
    metallic: float = 0.0,
    coat: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35 if metallic == 0.0 else 0.5
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def make_loft_mesh(
    name: str,
    rings: Sequence[Tuple[float, float, float]],
    segs: int = 24,
    cap_bottom: bool = True,
    cap_top: bool = True,
    offset_y: Optional[Sequence[float]] = None,
    offset_x: Optional[Sequence[float]] = None,
    z_mod_fn=None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    ring_verts: List[List[bmesh.types.BMVert]] = []
    for i, r in enumerate(rings):
        z, rx, ry = r[0], r[1], r[2]
        oy = offset_y[i] if offset_y else 0.0
        ox = offset_x[i] if offset_x else 0.0
        row: List[bmesh.types.BMVert] = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            vx = ox + math.cos(ang) * rx
            vy = oy + math.sin(ang) * ry
            vz = z + (z_mod_fn(i, ang, vx, vy, z) if z_mod_fn else 0.0)
            row.append(bm.verts.new((vx, vy, vz)))
        ring_verts.append(row)

    for i in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[i], ring_verts[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    if cap_bottom and ring_verts:
        z0 = rings[0][0]
        oy0 = offset_y[0] if offset_y else 0.0
        ox0 = offset_x[0] if offset_x else 0.0
        cb = bm.verts.new((ox0, oy0, z0))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_verts[0][sn], ring_verts[0][s], cb))

    if cap_top and ring_verts:
        zt = rings[-1][0]
        oyt = offset_y[-1] if offset_y else 0.0
        oxt = offset_x[-1] if offset_x else 0.0
        ct = bm.verts.new((oxt, oyt, zt))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_verts[-1][s], ring_verts[-1][sn], ct))

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


def make_uv_sphere(
    name: str,
    radius: Tuple[float, float, float],
    center: Tuple[float, float, float],
    segs: int = 20,
    rings: int = 12,
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(radius), verts=list(bm.verts))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


def make_beveled_box(
    name: str,
    size: Tuple[float, float, float],
    center: Tuple[float, float, float],
    bevel: float = 0.010,
    segs: int = 2,
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(size) * 0.30),
            segments=segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


def make_cylinder(
    name: str,
    r1: float,
    r2: float,
    depth: float,
    center: Tuple[float, float, float],
    segs: int = 18,
    rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth
    )
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


def assign_mat(obj: bpy.types.Object, mat: bpy.types.Material) -> bpy.types.Object:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
    return obj


def bind_part_to_bone(obj: bpy.types.Object, armature: bpy.types.Object, bone_name: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = armature
    obj.parent = armature


def create_humanoid_armature(
    name: str,
    hip_z: float,
    waist_z: float,
    chest_z: float,
    neck_z: float,
    head_z: float,
    top_z: float,
    shoulder_x: float,
    shoulder_z: float,
    elbow_z: float,
    wrist_z: float,
    hand_tip_z: float,
    hip_x: float,
    knee_z: float,
    ankle_z: float,
) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(name)
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname: str, head, tail, parent_name: Optional[str] = None, connected: bool = False):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent_name:
            b.parent = eb[parent_name]
            b.use_connect = connected
        return b

    add_bone("Hips", (0.0, 0.0, hip_z), (0.0, 0.0, waist_z))
    add_bone("Spine", (0.0, 0.0, waist_z), (0.0, 0.0, chest_z), "Hips", True)
    add_bone("Chest", (0.0, 0.0, chest_z), (0.0, 0.0, neck_z), "Spine", True)
    add_bone("Neck", (0.0, 0.0, neck_z), (0.0, 0.0, head_z), "Chest", True)
    add_bone("Head", (0.0, 0.0, head_z), (0.0, 0.0, top_z), "Neck", True)

    for side, sx in (("L", -1.0), ("R", 1.0)):
        add_bone(
            f"UpperArm_{side}",
            (sx * shoulder_x, 0.0, shoulder_z),
            (sx * (shoulder_x + 0.02), 0.0, elbow_z),
            "Chest",
            False,
        )
        add_bone(
            f"LowerArm_{side}",
            (sx * (shoulder_x + 0.02), 0.0, elbow_z),
            (sx * (shoulder_x + 0.025), 0.0, wrist_z),
            f"UpperArm_{side}",
            True,
        )
        add_bone(
            f"Hand_{side}",
            (sx * (shoulder_x + 0.025), 0.0, wrist_z),
            (sx * (shoulder_x + 0.025), 0.0, hand_tip_z),
            f"LowerArm_{side}",
            True,
        )
        add_bone(
            f"UpperLeg_{side}",
            (sx * hip_x, 0.0, hip_z),
            (sx * hip_x, 0.0, knee_z),
            "Hips",
            False,
        )
        add_bone(
            f"LowerLeg_{side}",
            (sx * hip_x, 0.0, knee_z),
            (sx * hip_x, 0.0, ankle_z),
            f"UpperLeg_{side}",
            True,
        )
        add_bone(
            f"Foot_{side}",
            (sx * hip_x, 0.0, ankle_z),
            (sx * hip_x, 0.14, 0.03),
            f"LowerLeg_{side}",
            True,
        )

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def add_shoe(name: str, x: float, length: float, width: float, height: float, mat: bpy.types.Material):
    shoe = make_uv_sphere(
        name,
        (width * 0.5, length * 0.5, height * 0.58),
        (x, length * 0.17, height * 0.50),
        segs=16,
        rings=10,
    )
    for v in shoe.data.vertices:
        if shoe.location.z + v.co.z < 0.012:
            v.co.z = 0.0 - shoe.location.z
    return assign_mat(shoe, mat)


def rot_deg(pb: bpy.types.PoseBone, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> None:
    pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")


def create_action_nla(arm_obj: bpy.types.Object, action_name: str, frames: int, pose_fn) -> None:
    anim_data = arm_obj.animation_data or arm_obj.animation_data_create()
    action = bpy.data.actions.new(name=action_name)
    action.use_fake_user = True
    anim_data.action = action
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
    step = 4
    sample_frames = list(range(0, frames, step)) + [frames]
    for f in sample_frames:
        t = (f / frames) * 2.0 * math.pi
        for pb in arm_obj.pose.bones:
            pb.location = Vector((0.0, 0.0, 0.0))
            pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pose_fn(arm_obj.pose.bones, t)
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert(data_path="rotation_euler", frame=f)
            if pb.name == "Hips":
                pb.keyframe_insert(data_path="location", frame=f)
    track = anim_data.nla_tracks.new()
    track.name = action_name
    strip = track.strips.new(action_name, 0, action)
    strip.action_frame_start = 0
    strip.action_frame_end = frames
    anim_data.action = None


def reset_pose(arm_obj: bpy.types.Object) -> None:
    for pb in arm_obj.pose.bones:
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")


def build_thief(out_dir: Path) -> None:
    clear_scene()
    m_suit = make_mat("ThiefMidnightSuit", "#101830", roughness=0.62)
    m_hat = make_mat("ThiefFedoraMidnight", "#0e1429", roughness=0.68)
    m_lapel = make_mat("ThiefBurgundyLapel", "#741830", roughness=0.42)
    m_shirt = make_mat("ThiefCreamShirt", "#efe6d2", roughness=0.58)
    m_glove = make_mat("ThiefWhiteGlove", "#f5f1e8", roughness=0.36)
    m_skin = make_mat("ThiefSkinMatte", "#d8b294", roughness=0.65)
    m_brass = make_mat("ThiefBrassRibbon", "#e2b858", roughness=0.22, metallic=0.92)
    m_shoe = make_mat("ThiefSoftShoe", "#0d0f16", roughness=0.32, coat=0.40)

    hip_z, waist_z, chest_z, neck_z, head_z, top_z = 0.90, 1.03, 1.24, 1.40, 1.47, 1.76
    shoulder_x, shoulder_z, elbow_z, wrist_z, hand_tip_z = 0.205, 1.35, 1.06, 0.80, 0.67
    hip_x, knee_z, ankle_z = 0.095, 0.48, 0.085

    arm = create_humanoid_armature(
        "ThiefRig",
        hip_z, waist_z, chest_z, neck_z, head_z, top_z,
        shoulder_x, shoulder_z, elbow_z, wrist_z, hand_tip_z,
        hip_x, knee_z, ankle_z,
    )
    parts: List[Tuple[bpy.types.Object, str]] = []

    # Pelvis esculpida suave + faldones traseros elegantes
    pelvis = assign_mat(make_loft_mesh(
        "Pelvis",
        [(0.83, 0.148, 0.106), (0.89, 0.156, 0.112), (0.96, 0.146, 0.106), (1.04, 0.130, 0.095)],
        segs=24,
    ), m_suit)
    parts.append((pelvis, "Hips"))
    # Faja/cinturilla burdeos discreta
    cummerbund = assign_mat(make_loft_mesh(
        "Cummerbund",
        [(0.995, 0.138, 0.104), (1.045, 0.132, 0.099)],
        segs=24,
    ), m_lapel)
    parts.append((cummerbund, "Hips"))

    for side, sx in (("L", -0.062), ("R", 0.062)):
        tail = assign_mat(make_uv_sphere(
            f"TuxedoTail_{side}", (0.062, 0.016, 0.145), (sx, -0.104, 0.89), segs=16, rings=10, rot_deg=(7.0, sx * 14.0, 0.0)
        ), m_suit)
        parts.append((tail, "Hips"))

    # Torso / esmoquin estilizado con curva de hombros suave
    jacket = assign_mat(make_loft_mesh(
        "TuxedoJacket",
        [
            (1.00, 0.130, 0.095),
            (1.12, 0.154, 0.110),
            (1.26, 0.194, 0.126),
            (1.36, 0.214, 0.122),
            (1.41, 0.160, 0.104),
            (1.435, 0.095, 0.078),
        ],
        segs=28,
    ), m_suit)
    parts.append((jacket, "Chest"))

    # Pechera crema en V elegante salida hacia delante (+Y) para evitar cortes
    shirt_v = assign_mat(make_loft_mesh(
        "ShirtFront",
        [(1.21, 0.026, 0.022), (1.29, 0.056, 0.026), (1.385, 0.068, 0.026), (1.425, 0.058, 0.022)],
        segs=16,
        offset_y=[0.118, 0.126, 0.120, 0.098],
    ), m_shirt)
    parts.append((shirt_v, "Chest"))

    # Solapas de chal burdeos en V + pajarita burdeos bien visible por delante
    for side, sx in (("L", -1.0), ("R", 1.0)):
        lapel = assign_mat(make_uv_sphere(
            f"BurgundyLapel_{side}", (0.032, 0.020, 0.135), (sx * 0.058, 0.130, 1.305), segs=14, rings=10, rot_deg=(12.0, sx * -24.0, sx * 10.0)
        ), m_lapel)
        parts.append((lapel, "Chest"))
    bowtie_l = assign_mat(make_uv_sphere("Bowtie_L", (0.032, 0.016, 0.020), (-0.026, 0.136, 1.390), segs=12, rings=8, rot_deg=(0.0, 14.0, 0.0)), m_lapel)
    bowtie_r = assign_mat(make_uv_sphere("Bowtie_R", (0.032, 0.016, 0.020), (0.026, 0.136, 1.390), segs=12, rings=8, rot_deg=(0.0, -14.0, 0.0)), m_lapel)
    bowtie_c = assign_mat(make_uv_sphere("Bowtie_Knot", (0.014, 0.016, 0.014), (0.0, 0.142, 1.390), segs=10, rings=8), m_lapel)
    # Pañuelo blanco en el bolsillo izquierdo (-X)
    pocket_sq = assign_mat(make_beveled_box("PocketSquare", (0.036, 0.012, 0.024), (-0.118, 0.128, 1.295), bevel=0.004, rot_deg=(0.0, 12.0, 16.0)), m_shirt)
    parts.extend([(bowtie_l, "Chest"), (bowtie_r, "Chest"), (bowtie_c, "Chest"), (pocket_sq, "Chest")])

    # Cuello y cabeza ovalada minimalista (sin ojos detallados)
    neck = assign_mat(make_cylinder("Neck", 0.048, 0.044, 0.10, (0.0, 0.0, 1.445), segs=16), m_skin)
    head = assign_mat(make_uv_sphere("Head", (0.094, 0.104, 0.120), (0.0, 0.006, 1.565), segs=24, rings=14), m_skin)
    parts.extend([(neck, "Neck"), (head, "Head")])

    # Fedora clásico elegante (copa baja con hendidura sutil y cinta de latón)
    def brim_wave(_i, _ang, _vx, vy, _z):
        if vy > 0.03:
            return -0.020 * (vy / 0.195)
        if vy < -0.03:
            return 0.014 * (-vy / 0.195)
        return 0.0

    def crown_pinch(i, _ang, vx, vy, _z):
        if i >= 3:
            return -0.014 * max(0.0, 1.0 - abs(vx) / 0.07)
        return 0.0

    brim = assign_mat(make_loft_mesh(
        "FedoraBrim",
        [(1.608, 0.185, 0.195), (1.622, 0.182, 0.192), (1.625, 0.105, 0.118)],
        segs=30,
        offset_y=[0.018, 0.018, 0.014],
        z_mod_fn=brim_wave,
    ), m_hat)
    crown = assign_mat(make_loft_mesh(
        "FedoraCrown",
        [(1.618, 0.108, 0.122), (1.665, 0.104, 0.118), (1.712, 0.092, 0.102), (1.732, 0.072, 0.080)],
        segs=28,
        offset_y=[0.014, 0.008, 0.000, -0.004],
        z_mod_fn=crown_pinch,
    ), m_hat)
    band = assign_mat(make_loft_mesh(
        "FedoraRibbon",
        [(1.622, 0.110, 0.124), (1.648, 0.108, 0.122)],
        segs=28,
        offset_y=[0.014, 0.011],
    ), m_brass)
    parts.extend([(brim, "Head"), (crown, "Head"), (band, "Head")])

    # Brazos con uniones esféricas (hombro, codo) y GUANTES BLANCOS nítidos
    for side, sx in (("L", -1.0), ("R", 1.0)):
        sh_cap = assign_mat(make_uv_sphere(f"Shoulder_{side}", (0.058, 0.058, 0.058), (sx * shoulder_x, 0.0, shoulder_z - 0.01), segs=16, rings=10), m_suit)
        uarm = assign_mat(make_loft_mesh(
            f"UpperArm_{side}",
            [(elbow_z, 0.044, 0.044), (shoulder_z - 0.01, 0.054, 0.054)],
            segs=16,
            offset_x=[sx * (shoulder_x + 0.02), sx * shoulder_x],
        ), m_suit)
        el_cap = assign_mat(make_uv_sphere(f"Elbow_{side}", (0.047, 0.047, 0.047), (sx * (shoulder_x + 0.02), 0.0, elbow_z), segs=14, rings=8), m_suit)
        larm = assign_mat(make_loft_mesh(
            f"LowerArm_{side}",
            [(wrist_z + 0.018, 0.038, 0.038), (elbow_z, 0.045, 0.045)],
            segs=16,
            offset_x=[sx * (shoulder_x + 0.025), sx * (shoulder_x + 0.02)],
        ), m_suit)
        cuff = assign_mat(make_cylinder(
            f"WhiteCuff_{side}", 0.037, 0.037, 0.036, (sx * (shoulder_x + 0.025), 0.0, wrist_z + 0.005), segs=16
        ), m_shirt)
        glove = assign_mat(make_uv_sphere(
            f"WhiteGlove_{side}", (0.045, 0.052, 0.072), (sx * (shoulder_x + 0.026), 0.012, wrist_z - 0.056), segs=16, rings=10
        ), m_glove)
        thumb = assign_mat(make_uv_sphere(
            f"WhiteThumb_{side}", (0.018, 0.022, 0.034), (sx * (shoulder_x - 0.006), 0.038, wrist_z - 0.046), segs=10, rings=8, rot_deg=(18.0, sx * 22.0, 0.0)
        ), m_glove)
        parts.extend([
            (sh_cap, f"UpperArm_{side}"), (uarm, f"UpperArm_{side}"),
            (el_cap, f"LowerArm_{side}"), (larm, f"LowerArm_{side}"), (cuff, f"LowerArm_{side}"),
            (glove, f"Hand_{side}"), (thumb, f"Hand_{side}"),
        ])

    # Piernas con uniones esféricas en cadera y rodilla
    for side, sx in (("L", -1.0), ("R", 1.0)):
        hip_cap = assign_mat(make_uv_sphere(f"HipCap_{side}", (0.074, 0.076, 0.074), (sx * hip_x, 0.0, hip_z - 0.01), segs=16, rings=10), m_suit)
        uleg = assign_mat(make_loft_mesh(
            f"UpperLeg_{side}",
            [(knee_z, 0.056, 0.058), (0.70, 0.068, 0.070), (hip_z - 0.01, 0.074, 0.076)],
            segs=16,
            offset_x=[sx * hip_x, sx * hip_x, sx * hip_x],
        ), m_suit)
        knee_cap = assign_mat(make_uv_sphere(f"KneeCap_{side}", (0.056, 0.058, 0.056), (sx * hip_x, 0.0, knee_z), segs=14, rings=8), m_suit)
        lleg = assign_mat(make_loft_mesh(
            f"LowerLeg_{side}",
            [(ankle_z, 0.042, 0.044), (0.28, 0.050, 0.052), (knee_z, 0.056, 0.058)],
            segs=16,
            offset_x=[sx * hip_x, sx * hip_x, sx * hip_x],
        ), m_suit)
        shoe = add_shoe(f"Shoe_{side}", sx * hip_x, length=0.22, width=0.095, height=0.088, mat=m_shoe)
        parts.extend([
            (hip_cap, f"UpperLeg_{side}"), (uleg, f"UpperLeg_{side}"),
            (knee_cap, f"LowerLeg_{side}"), (lleg, f"LowerLeg_{side}"), (shoe, f"Foot_{side}"),
        ])

    for obj, bone_name in parts:
        bind_part_to_bone(obj, arm, bone_name)

    # Animaciones en ciclo (rx > 0 => extremo inferior hacia DELANTE +Y!)
    def anim_idle(pb, t: float) -> None:
        s = math.sin(t)
        pb["Hips"].location.z = 0.010 * s
        rot_deg(pb["Chest"], rx=1.8 * s, rz=1.5 * math.cos(t * 0.5))
        rot_deg(pb["Head"], rx=-1.5 * s, rz=-2.5 * math.sin(t * 0.5))
        rot_deg(pb["UpperArm_L"], rx=-4.0 + 2.0 * s, ry=4.0)
        rot_deg(pb["UpperArm_R"], rx=-4.0 - 2.0 * s, ry=-4.0)
        rot_deg(pb["LowerArm_L"], rx=14.0)
        rot_deg(pb["LowerArm_R"], rx=14.0)

    def anim_walk(pb, t: float) -> None:
        s = math.sin(t)
        c = math.cos(t)
        pb["Hips"].location.z = 0.025 * abs(s) - 0.012
        rot_deg(pb["Hips"], rz=5.0 * s)
        rot_deg(pb["Chest"], rx=4.0, rz=-7.0 * s)
        rot_deg(pb["Head"], rx=-3.0, rz=3.0 * s)
        rot_deg(pb["UpperLeg_L"], rx=28.0 * s)
        rot_deg(pb["LowerLeg_L"], rx=-max(0.0, 32.0 * c))
        rot_deg(pb["UpperLeg_R"], rx=-28.0 * s)
        rot_deg(pb["LowerLeg_R"], rx=-max(0.0, -32.0 * c))
        rot_deg(pb["UpperArm_L"], rx=-24.0 * s, ry=4.0)
        rot_deg(pb["LowerArm_L"], rx=18.0 + 10.0 * max(0.0, -s))
        rot_deg(pb["UpperArm_R"], rx=24.0 * s, ry=-4.0)
        rot_deg(pb["LowerArm_R"], rx=18.0 + 10.0 * max(0.0, s))

    def anim_crouch_idle(pb, t: float) -> None:
        s = math.sin(t)
        pb["Hips"].location.z = -0.24 + 0.012 * s
        rot_deg(pb["Spine"], rx=-14.0)
        rot_deg(pb["Chest"], rx=-12.0 - 1.5 * s)
        rot_deg(pb["Head"], rx=22.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            rot_deg(pb[f"UpperLeg_{side}"], rx=46.0, ry=sx * -5.0)
            rot_deg(pb[f"LowerLeg_{side}"], rx=-80.0)
            rot_deg(pb[f"Foot_{side}"], rx=34.0)
        rot_deg(pb["UpperArm_L"], rx=18.0, ry=8.0)
        rot_deg(pb["LowerArm_L"], rx=34.0)
        rot_deg(pb["UpperArm_R"], rx=18.0, ry=-8.0)
        rot_deg(pb["LowerArm_R"], rx=34.0)

    def anim_crouch_walk(pb, t: float) -> None:
        s = math.sin(t)
        c = math.cos(t)
        pb["Hips"].location.z = -0.24 + 0.020 * abs(s)
        rot_deg(pb["Hips"], rz=4.0 * s)
        rot_deg(pb["Spine"], rx=-16.0)
        rot_deg(pb["Chest"], rx=-12.0, rz=-5.0 * s)
        rot_deg(pb["Head"], rx=24.0)
        rot_deg(pb["UpperLeg_L"], rx=44.0 + 20.0 * s)
        rot_deg(pb["LowerLeg_L"], rx=-74.0 - 14.0 * c)
        rot_deg(pb["Foot_L"], rx=30.0)
        rot_deg(pb["UpperLeg_R"], rx=44.0 - 20.0 * s)
        rot_deg(pb["LowerLeg_R"], rx=-74.0 + 14.0 * c)
        rot_deg(pb["Foot_R"], rx=30.0)
        rot_deg(pb["UpperArm_L"], rx=16.0 - 16.0 * s, ry=8.0)
        rot_deg(pb["LowerArm_L"], rx=42.0)
        rot_deg(pb["UpperArm_R"], rx=16.0 + 16.0 * s, ry=-8.0)
        rot_deg(pb["LowerArm_R"], rx=42.0)

    def anim_run(pb, t: float) -> None:
        s = math.sin(t)
        c = math.cos(t)
        pb["Hips"].location.z = 0.055 * abs(s) - 0.03
        rot_deg(pb["Hips"], rz=8.0 * s)
        rot_deg(pb["Spine"], rx=-10.0)
        rot_deg(pb["Chest"], rx=-12.0, rz=-11.0 * s)
        rot_deg(pb["Head"], rx=16.0)
        rot_deg(pb["UpperLeg_L"], rx=46.0 * s)
        rot_deg(pb["LowerLeg_L"], rx=-max(0.0, 60.0 * c))
        rot_deg(pb["UpperLeg_R"], rx=-46.0 * s)
        rot_deg(pb["LowerLeg_R"], rx=-max(0.0, -60.0 * c))
        rot_deg(pb["UpperArm_L"], rx=-40.0 * s, ry=6.0)
        rot_deg(pb["LowerArm_L"], rx=56.0)
        rot_deg(pb["UpperArm_R"], rx=40.0 * s, ry=-6.0)
        rot_deg(pb["LowerArm_R"], rx=56.0)

    create_action_nla(arm, "idle", 48, anim_idle)
    create_action_nla(arm, "walk", 28, anim_walk)
    create_action_nla(arm, "crouch_idle", 48, anim_crouch_idle)
    create_action_nla(arm, "crouch_walk", 32, anim_crouch_walk)
    create_action_nla(arm, "run", 18, anim_run)
    reset_pose(arm)
    export_glb(out_dir / "thief_velvet.glb")


def build_guard(out_dir: Path) -> None:
    clear_scene()
    m_navy = make_mat("GuardNavyUniform", "#162646", roughness=0.62)
    m_shirt = make_mat("GuardLightBlueShirt", "#92b4da", roughness=0.58)
    m_tie = make_mat("GuardDarkTie", "#0f172b", roughness=0.50)
    m_brass = make_mat("GuardBrass", "#e2b858", roughness=0.22, metallic=0.92)
    m_leather = make_mat("GuardLeather", "#2c1912", roughness=0.38, coat=0.22)
    m_boot = make_mat("GuardBootBlack", "#101218", roughness=0.30, coat=0.45)
    m_skin = make_mat("GuardSkinMatte", "#d4ad8e", roughness=0.65)
    m_hair = make_mat("GuardMustache", "#36251c", roughness=0.78)
    m_talc = make_mat("GuardTalcCan", "#ece3d0", roughness=0.45)
    m_radio = make_mat("GuardWalkie", "#252933", roughness=0.46, metallic=0.20)
    m_lens = make_mat("GuardFlashlightLens", "#f5ebd2", roughness=0.18)

    hip_z, waist_z, chest_z, neck_z, head_z, top_z = 0.90, 1.05, 1.27, 1.44, 1.52, 1.82
    shoulder_x, shoulder_z, elbow_z, wrist_z, hand_tip_z = 0.258, 1.38, 1.08, 0.82, 0.69
    hip_x, knee_z, ankle_z = 0.112, 0.48, 0.095

    arm = create_humanoid_armature(
        "GuardRig",
        hip_z, waist_z, chest_z, neck_z, head_z, top_z,
        shoulder_x, shoulder_z, elbow_z, wrist_z, hand_tip_z,
        hip_x, knee_z, ankle_z,
    )
    parts: List[Tuple[bpy.types.Object, str]] = []

    # Pelvis robusta + cinturón de cuero con hebilla y herramientas
    pelvis = assign_mat(make_loft_mesh(
        "Pelvis",
        [(0.81, 0.182, 0.132), (0.90, 0.190, 0.140), (0.98, 0.184, 0.136), (1.06, 0.174, 0.130)],
        segs=24,
    ), m_navy)
    belt = assign_mat(make_loft_mesh(
        "LeatherBelt",
        [(0.985, 0.192, 0.145), (1.045, 0.186, 0.142)],
        segs=26,
    ), m_leather)
    buckle = assign_mat(make_beveled_box("BrassBuckle", (0.072, 0.032, 0.056), (0.0, 0.146, 1.015), bevel=0.008), m_brass)
    talc = assign_mat(make_cylinder("TalcBottle", 0.038, 0.036, 0.125, (-0.205, 0.04, 0.99), segs=16), m_talc)
    talc_cap = assign_mat(make_cylinder("TalcCap", 0.022, 0.022, 0.024, (-0.205, 0.04, 1.062), segs=14), m_brass)
    keyring = assign_mat(make_cylinder("KeyReel", 0.032, 0.032, 0.022, (0.205, 0.05, 1.00), segs=16, rot_deg=(0.0, 90.0, 0.0)), m_brass)
    walkie = assign_mat(make_beveled_box("WalkieBody", (0.056, 0.042, 0.145), (-0.15, -0.118, 1.055), bevel=0.008), m_radio)
    ant = assign_mat(make_cylinder("WalkieAntenna", 0.006, 0.004, 0.16, (-0.16, -0.118, 1.19), segs=8), m_boot)
    parts.extend([
        (pelvis, "Hips"), (belt, "Hips"), (buckle, "Hips"),
        (talc, "Hips"), (talc_cap, "Hips"), (keyring, "Hips"),
        (walkie, "Hips"), (ant, "Hips"),
    ])

    # Torso robusto + camisa azul claro + corbata adelantada + placa octogonal + charreteras
    jacket = assign_mat(make_loft_mesh(
        "GuardJacket",
        [
            (1.03, 0.174, 0.130),
            (1.16, 0.205, 0.146),
            (1.30, 0.246, 0.156),
            (1.40, 0.264, 0.150),
            (1.45, 0.195, 0.125),
            (1.47, 0.112, 0.095),
        ],
        segs=28,
    ), m_navy)
    shirt_v = assign_mat(make_loft_mesh(
        "GuardShirt",
        [(1.23, 0.052, 0.028), (1.35, 0.082, 0.032), (1.445, 0.084, 0.030)],
        segs=16,
        offset_y=[0.142, 0.146, 0.126],
    ), m_shirt)
    tie = assign_mat(make_beveled_box(
        "GuardTie", (0.032, 0.018, 0.185), (0.0, 0.178, 1.335), bevel=0.005, rot_deg=(4.0, 0.0, 0.0)
    ), m_tie)
    tie_knot = assign_mat(make_uv_sphere("GuardTieKnot", (0.020, 0.016, 0.018), (0.0, 0.168, 1.425), segs=10, rings=8), m_tie)
    badge = assign_mat(make_cylinder(
        "BrassBadge", 0.036, 0.032, 0.016, (-0.112, 0.154, 1.315), segs=8, rot_deg=(80.0, 0.0, 0.0)
    ), m_brass)
    parts.extend([(jacket, "Chest"), (shirt_v, "Chest"), (tie, "Chest"), (tie_knot, "Chest"), (badge, "Chest")])

    for side, sx in (("L", -1.0), ("R", 1.0)):
        epaulette = assign_mat(make_beveled_box(
            f"Epaulette_{side}", (0.095, 0.056, 0.020), (sx * 0.195, 0.0, 1.438), bevel=0.006, rot_deg=(0.0, sx * 16.0, 0.0)
        ), m_brass)
        parts.append((epaulette, "Chest"))

    # Cuello, cabeza minimalista y bigote sobrio estilizado
    neck = assign_mat(make_cylinder("Neck", 0.062, 0.058, 0.10, (0.0, 0.0, 1.485), segs=16), m_skin)
    head = assign_mat(make_uv_sphere("Head", (0.106, 0.114, 0.126), (0.0, 0.006, 1.615), segs=24, rings=14), m_skin)
    mustache_l = assign_mat(make_uv_sphere("Mustache_L", (0.034, 0.016, 0.016), (-0.022, 0.114, 1.568), segs=12, rings=8, rot_deg=(0.0, 16.0, -10.0)), m_hair)
    mustache_r = assign_mat(make_uv_sphere("Mustache_R", (0.034, 0.016, 0.016), (0.022, 0.114, 1.568), segs=12, rings=8, rot_deg=(0.0, -16.0, 10.0)), m_hair)
    parts.extend([(neck, "Neck"), (head, "Head"), (mustache_l, "Head"), (mustache_r, "Head")])

    # Gorra de plato clásica con visera negra brillante y escudo de latón
    cap_band = assign_mat(make_cylinder("CapBand", 0.124, 0.124, 0.048, (0.0, 0.008, 1.705), segs=24), m_boot)
    cap_brass_band = assign_mat(make_cylinder("CapBrassBand", 0.127, 0.127, 0.012, (0.0, 0.008, 1.690), segs=24), m_brass)
    cap_crown = assign_mat(make_loft_mesh(
        "CapCrown",
        [(1.725, 0.126, 0.130), (1.768, 0.155, 0.160), (1.812, 0.148, 0.152), (1.820, 0.080, 0.085)],
        segs=24,
        offset_y=[0.008, 0.018, 0.018, 0.012],
    ), m_navy)
    visor = assign_mat(make_uv_sphere("CapVisor", (0.118, 0.100, 0.016), (0.0, 0.118, 1.678), segs=20, rings=8, rot_deg=(12.0, 0.0, 0.0)), m_boot)
    cap_badge = assign_mat(make_cylinder("CapBadge", 0.026, 0.022, 0.014, (0.0, 0.156, 1.756), segs=8, rot_deg=(78.0, 0.0, 0.0)), m_brass)
    parts.extend([(cap_band, "Head"), (cap_brass_band, "Head"), (cap_crown, "Head"), (visor, "Head"), (cap_badge, "Head")])

    # Brazos con uniones esféricas (hombro, codo) y manos
    for side, sx in (("L", -1.0), ("R", 1.0)):
        sh_cap = assign_mat(make_uv_sphere(f"Shoulder_{side}", (0.072, 0.072, 0.072), (sx * shoulder_x, 0.0, shoulder_z - 0.01), segs=16, rings=10), m_navy)
        uarm = assign_mat(make_loft_mesh(
            f"UpperArm_{side}",
            [(elbow_z, 0.056, 0.056), (shoulder_z - 0.01, 0.068, 0.068)],
            segs=16,
            offset_x=[sx * (shoulder_x + 0.02), sx * shoulder_x],
        ), m_navy)
        el_cap = assign_mat(make_uv_sphere(f"Elbow_{side}", (0.059, 0.059, 0.059), (sx * (shoulder_x + 0.02), 0.0, elbow_z), segs=14, rings=8), m_navy)
        larm = assign_mat(make_loft_mesh(
            f"LowerArm_{side}",
            [(wrist_z, 0.048, 0.048), (elbow_z, 0.056, 0.056)],
            segs=16,
            offset_x=[sx * (shoulder_x + 0.025), sx * (shoulder_x + 0.02)],
        ), m_navy)
        hand = assign_mat(make_uv_sphere(
            f"Hand_{side}", (0.046, 0.050, 0.064), (sx * (shoulder_x + 0.025), 0.010, wrist_z - 0.048), segs=14, rings=10
        ), m_skin)
        parts.extend([
            (sh_cap, f"UpperArm_{side}"), (uarm, f"UpperArm_{side}"),
            (el_cap, f"LowerArm_{side}"), (larm, f"LowerArm_{side}"),
            (hand, f"Hand_{side}"),
        ])

    # Linterna Maglite clásica negra con aro de latón sostenida en Hand_R apuntando en +Y (DELANTE)
    mag_x = shoulder_x + 0.025
    mag_z = wrist_z - 0.048
    mag_body = assign_mat(make_cylinder("MagliteBody", 0.022, 0.022, 0.30, (mag_x, 0.06, mag_z), segs=16, rot_deg=(90.0, 0.0, 0.0)), m_boot)
    mag_head = assign_mat(make_cylinder("MagliteHead", 0.036, 0.025, 0.075, (mag_x, 0.21, mag_z), segs=16, rot_deg=(90.0, 0.0, 0.0)), m_boot)
    mag_ring = assign_mat(make_cylinder("MagliteBrassRing", 0.038, 0.038, 0.018, (mag_x, 0.242, mag_z), segs=16, rot_deg=(90.0, 0.0, 0.0)), m_brass)
    mag_lens = assign_mat(make_cylinder("MagliteLens", 0.031, 0.031, 0.012, (mag_x, 0.252, mag_z), segs=16, rot_deg=(90.0, 0.0, 0.0)), m_lens)
    parts.extend([(mag_body, "Hand_R"), (mag_head, "Hand_R"), (mag_ring, "Hand_R"), (mag_lens, "Hand_R")])

    # Piernas firmes con uniones esféricas en cadera/rodilla y botas gruesas
    for side, sx in (("L", -1.0), ("R", 1.0)):
        hip_cap = assign_mat(make_uv_sphere(f"HipCap_{side}", (0.090, 0.092, 0.090), (sx * hip_x, 0.0, hip_z - 0.01), segs=16, rings=10), m_navy)
        uleg = assign_mat(make_loft_mesh(
            f"UpperLeg_{side}",
            [(knee_z, 0.070, 0.072), (0.70, 0.084, 0.086), (hip_z - 0.01, 0.090, 0.092)],
            segs=16,
            offset_x=[sx * hip_x, sx * hip_x, sx * hip_x],
        ), m_navy)
        knee_cap = assign_mat(make_uv_sphere(f"KneeCap_{side}", (0.070, 0.072, 0.070), (sx * hip_x, 0.0, knee_z), segs=14, rings=8), m_navy)
        lleg = assign_mat(make_loft_mesh(
            f"LowerLeg_{side}",
            [(ankle_z, 0.056, 0.058), (0.28, 0.064, 0.066), (knee_z, 0.070, 0.072)],
            segs=16,
            offset_x=[sx * hip_x, sx * hip_x, sx * hip_x],
        ), m_navy)
        shoe = add_shoe(f"Boot_{side}", sx * hip_x, length=0.25, width=0.115, height=0.105, mat=m_boot)
        parts.extend([
            (hip_cap, f"UpperLeg_{side}"), (uleg, f"UpperLeg_{side}"),
            (knee_cap, f"LowerLeg_{side}"), (lleg, f"LowerLeg_{side}"), (shoe, f"Foot_{side}"),
        ])

    for obj, bone_name in parts:
        bind_part_to_bone(obj, arm, bone_name)

    # Animaciones en ciclo (rx > 0 => extremo inferior hacia DELANTE +Y!)
    def anim_idle(pb, t: float) -> None:
        s = math.sin(t)
        pb["Hips"].location.z = 0.008 * s
        rot_deg(pb["Chest"], rx=-1.2 * s, rz=2.0 * math.sin(t * 0.5))
        rot_deg(pb["Head"], rz=-3.0 * math.sin(t * 0.5))
        rot_deg(pb["UpperArm_L"], rx=-4.0, ry=6.0)
        rot_deg(pb["LowerArm_L"], rx=12.0)
        # Brazo derecho sostiene la Maglite al frente y ligeramente elevada
        rot_deg(pb["UpperArm_R"], rx=28.0, ry=-8.0)
        rot_deg(pb["LowerArm_R"], rx=56.0 + 3.0 * s)
        # Compensar inclinación del brazo para que la Maglite apunte horizontal hacia +Y
        rot_deg(pb["Hand_R"], rx=-84.0, rz=6.0 * s)

    def anim_walk_flashlight(pb, t: float) -> None:
        s = math.sin(t)
        c = math.cos(t)
        pb["Hips"].location.z = 0.022 * abs(s) - 0.012
        rot_deg(pb["Hips"], rz=4.0 * s)
        rot_deg(pb["Chest"], rx=-3.0, rz=-5.0 * s)
        rot_deg(pb["Head"], rx=2.5, rz=4.0 * s)
        rot_deg(pb["UpperLeg_L"], rx=24.0 * s)
        rot_deg(pb["LowerLeg_L"], rx=-max(0.0, 26.0 * c))
        rot_deg(pb["UpperLeg_R"], rx=-24.0 * s)
        rot_deg(pb["LowerLeg_R"], rx=-max(0.0, -26.0 * c))
        rot_deg(pb["UpperArm_L"], rx=-20.0 * s, ry=6.0)
        rot_deg(pb["LowerArm_L"], rx=16.0)
        rot_deg(pb["UpperArm_R"], rx=30.0 + 2.0 * c, ry=-8.0)
        rot_deg(pb["LowerArm_R"], rx=54.0)
        rot_deg(pb["Hand_R"], rx=-84.0, rz=12.0 * s)

    def anim_run(pb, t: float) -> None:
        s = math.sin(t)
        c = math.cos(t)
        pb["Hips"].location.z = 0.048 * abs(s) - 0.028
        rot_deg(pb["Hips"], rz=6.0 * s)
        rot_deg(pb["Spine"], rx=-8.0)
        rot_deg(pb["Chest"], rx=-9.0, rz=-8.0 * s)
        rot_deg(pb["Head"], rx=12.0)
        rot_deg(pb["UpperLeg_L"], rx=40.0 * s)
        rot_deg(pb["LowerLeg_L"], rx=-max(0.0, 52.0 * c))
        rot_deg(pb["UpperLeg_R"], rx=-40.0 * s)
        rot_deg(pb["LowerLeg_R"], rx=-max(0.0, -52.0 * c))
        rot_deg(pb["UpperArm_L"], rx=-34.0 * s, ry=6.0)
        rot_deg(pb["LowerArm_L"], rx=48.0)
        rot_deg(pb["UpperArm_R"], rx=34.0, ry=-8.0)
        rot_deg(pb["LowerArm_R"], rx=50.0)
        rot_deg(pb["Hand_R"], rx=-84.0, rz=6.0 * s)

    create_action_nla(arm, "idle", 48, anim_idle)
    create_action_nla(arm, "walk_flashlight", 32, anim_walk_flashlight)
    create_action_nla(arm, "run", 20, anim_run)
    reset_pose(arm)
    export_glb(out_dir / "guard_velvet.glb")


def export_glb(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            ev = obj.evaluated_get(depsgraph)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            total_tris += len(me.loop_triangles)
            ev.to_mesh_clear()

    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_reset_pose_bones=True,
    )
    print(f"Exportado: {path} ({path.stat().st_size} bytes, {total_tris} tris)")


def main() -> None:
    out_dir = parse_out_dir()
    build_thief(out_dir)
    build_guard(out_dir)
    print(f"Personajes diorama_v2 listos en {out_dir}")


if __name__ == "__main__":
    main()
