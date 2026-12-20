#!/usr/bin/env python3
"""Genera las carcasas arquitectónicas continuas (0 solapes, 0 z-fighting) y los
props propios refinados «Terciopelo y Latón» (Bloque 1, skill level-design).

Reglas aplicadas:
- 1 unidad Blender = 1 m Godot (export_yup=True: Blender X,Y,Z -> Godot X,Z,-Y).
- Normales limpias: use_smooth=False en muros, zócalos, molduras, pilastras,
  tapas, escritorios y carcasas CRT; use_smooth=True solo en cilindros y cordones.
- Cero tramos solapados; muros compartidos no se duplican entre salas.

Uso: blender -b -P tools/blender_scripts/gen_diorama_architecture_v2.py
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
TEX_DIR = ROOT / "assets" / "textures" / "velvet_brass"
OUT_DIR = ROOT / "assets" / "models" / "diorama_v2"
WALL_H = 2.80
CUT_H = 0.55
WALL_D = 0.25


def hex_rgba(value: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    c = value.lstrip("#")
    def s2l(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (s2l(int(c[0:2], 16) / 255.0), s2l(int(c[2:4], 16) / 255.0), s2l(int(c[4:6], 16) / 255.0), alpha)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(path: Path, colorspace: str) -> bpy.types.Image:
    key = str(path.resolve())
    for img in bpy.data.images:
        if img.filepath == key:
            return img
    img = bpy.data.images.load(key)
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_mat(
    name: str,
    tex_prefix: Optional[str] = None,
    color_hex: str = "#808080",
    roughness: float = 0.5,
    metallic: float = 0.0,
    normal_strength: float = 0.55,
    emission_hex: Optional[str] = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if tex_prefix:
        alb_p = TEX_DIR / f"{tex_prefix}_albedo.png"
        rgh_p = TEX_DIR / f"{tex_prefix}_roughness.png"
        nrm_p = TEX_DIR / f"{tex_prefix}_normal.png"
        if alb_p.exists():
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = load_image(alb_p, "sRGB")
            nt.links.new(n.outputs["Color"], bsdf.inputs["Base Color"])
        if rgh_p.exists():
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = load_image(rgh_p, "Non-Color")
            nt.links.new(n.outputs["Color"], bsdf.inputs["Roughness"])
        if nrm_p.exists():
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = load_image(nrm_p, "Non-Color")
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = normal_strength
            nt.links.new(n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def get_mats() -> Dict[str, bpy.types.Material]:
    return {
        "VelvetBurgundy": make_pbr_mat("VelvetBurgundy", "velvet_burgundy", "#5a1628", 0.86, 0.0, 0.50),
        "VelvetEmerald": make_pbr_mat("VelvetEmerald", "velvet_emerald", "#1d3636", 0.86, 0.0, 0.50),
        "MahoganyWood": make_pbr_mat("MahoganyWood", "mahogany_wood", "#2a1610", 0.38, 0.0, 0.45),
        "BrushedBrass": make_pbr_mat("BrushedBrass", "brushed_brass", "#d8ae52", 0.24, 0.90, 0.25),
        "GuardWall": make_pbr_mat("GuardWall", None, "#26324d", 0.72, 0.04),
        "WallCapMatte": make_pbr_mat("WallCapMatte", None, "#0d0f17", 0.95, 0.0),
        "MarbleDark": make_pbr_mat("MarbleDark", None, "#161d33", 0.24, 0.0),
        "MarbleCream": make_pbr_mat("MarbleCream", None, "#dfd6c5", 0.26, 0.0),
        "DarkSteel": make_pbr_mat("DarkSteel", None, "#1d222e", 0.42, 0.78),
        "CrtChassis": make_pbr_mat("CrtChassis", None, "#3c3832", 0.56, 0.08),
        "CrtBezel": make_pbr_mat("CrtBezel", None, "#22201d", 0.62, 0.12),
        "CrtScreenGreen": make_pbr_mat("CrtScreenGreen", None, "#1e3a2d", 0.20, 0.0, emission_hex="#6ee6a0", emission_strength=1.25),
        "CrtScreenAmber": make_pbr_mat("CrtScreenAmber", None, "#3d2c16", 0.20, 0.0, emission_hex="#ffba5a", emission_strength=1.10),
        "SconceGlow": make_pbr_mat("SconceGlow", None, "#fff0c8", 0.18, 0.0, emission_hex="#ffd682", emission_strength=2.2),
        "CordBurgundy": make_pbr_mat("CordBurgundy", "velvet_burgundy", "#6c182c", 0.80, 0.0, 0.40),
    }


def apply_box_uv(bm: bmesh.types.BMesh, scale: float = 0.45) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def arch_box(
    name: str,
    size: Tuple[float, float, float],
    center: Tuple[float, float, float],
    mat: bpy.types.Material,
    bevel: float = 0.004,
    uv_scale: float = 0.45,
) -> bpy.types.Object:
    """Caja arquitectónica/mueble con normales planas limpias (cero efecto almohadón)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(size) * 0.10),
            segments=1,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.normal_update()
    apply_box_uv(bm, scale=uv_scale)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    bpy.context.collection.objects.link(obj)
    return obj


def smooth_cyl(
    name: str,
    r1: float,
    r2: float,
    depth: float,
    center: Tuple[float, float, float],
    mat: bpy.types.Material,
    segs: int = 24,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth
    )
    bm.normal_update()
    apply_box_uv(bm, scale=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


def collider_box(name: str, size: Tuple[float, float, float], center: Tuple[float, float, float]) -> None:
    mesh = bpy.data.meshes.new(f"{name}-colonly")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}-colonly", mesh)
    obj.location = Vector(center)
    bpy.context.collection.objects.link(obj)


def add_wall_segment(
    tag: str,
    x0: float,
    x1: float,
    y_pos: float,
    axis: str,
    panel_mat: bpy.types.Material,
    mats: Dict[str, bpy.types.Material],
    height: float = WALL_H,
) -> None:
    """Crea un único tramo continuo sin costuras a lo largo de X (axis='x') o Y (axis='y')."""
    length = abs(x1 - x0)
    mid = (x0 + x1) * 0.5
    if axis == "x":
        sz = lambda w, d, h: (w, d, h)
        ct = lambda z: (mid, y_pos, z)
    else:
        sz = lambda w, d, h: (d, w, h)
        ct = lambda z: (y_pos, mid, z)

    plinth_h = min(0.50, height - 0.06)
    arch_box(f"{tag}_Plinth", sz(length, WALL_D + 0.02, plinth_h), ct(plinth_h * 0.5), mats["MahoganyWood"], bevel=0.004)
    if height <= CUT_H + 0.02:
        arch_box(f"{tag}_BrassTop", sz(length, WALL_D + 0.04, 0.04), ct(plinth_h + 0.02), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Cap", sz(length, WALL_D + 0.02, 0.04), ct(height - 0.02), mats["WallCapMatte"], bevel=0.002)
    else:
        arch_box(f"{tag}_Dado", sz(length, WALL_D + 0.04, 0.05), ct(0.525), mats["BrushedBrass"], bevel=0.003)
        panel_h = height - 0.55 - 0.14
        arch_box(f"{tag}_Panel", sz(length, WALL_D, panel_h), ct(0.55 + panel_h * 0.5), panel_mat, bevel=0.002, uv_scale=0.38)
        arch_box(f"{tag}_Cornice", sz(length, WALL_D + 0.04, 0.08), ct(height - 0.10), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Cap", sz(length, WALL_D + 0.02, 0.06), ct(height - 0.03), mats["WallCapMatte"], bevel=0.002)
    collider_box(tag, sz(length, WALL_D, height), ct(height * 0.5))


def add_pilaster(tag: str, x: float, y: float, mats: Dict[str, bpy.types.Material]) -> None:
    """Pilastra de esquina o jamba en caoba con collarines y base de latón."""
    arch_box(f"{tag}_Shaft", (0.33, 0.33, WALL_H - 0.06), (x, y, (WALL_H - 0.06) * 0.5), mats["MahoganyWood"], bevel=0.005)
    arch_box(f"{tag}_Base", (0.37, 0.37, 0.14), (x, y, 0.07), mats["BrushedBrass"], bevel=0.004)
    arch_box(f"{tag}_Dado", (0.38, 0.38, 0.06), (x, y, 0.53), mats["BrushedBrass"], bevel=0.004)
    arch_box(f"{tag}_Crown", (0.38, 0.38, 0.09), (x, y, WALL_H - 0.10), mats["BrushedBrass"], bevel=0.004)
    arch_box(f"{tag}_Cap", (0.35, 0.35, 0.06), (x, y, WALL_H - 0.03), mats["WallCapMatte"], bevel=0.002)


def add_arch_lintel(
    tag: str,
    span_start: float,
    span_end: float,
    pos_perp: float,
    axis: str,
    panel_mat: bpy.types.Material,
    mats: Dict[str, bpy.types.Material],
) -> None:
    mid = (span_start + span_end) * 0.5
    span = abs(span_end - span_start)
    open_h = 2.22
    lintel_h = WALL_H - open_h - 0.06
    if axis == "x":
        arch_box(f"{tag}_JambL", (0.14, WALL_D + 0.06, open_h), (span_start + 0.07, pos_perp, open_h * 0.5), mats["MahoganyWood"], bevel=0.004)
        arch_box(f"{tag}_JambR", (0.14, WALL_D + 0.06, open_h), (span_end - 0.07, pos_perp, open_h * 0.5), mats["MahoganyWood"], bevel=0.004)
        arch_box(f"{tag}_TrimL", (0.04, WALL_D + 0.08, open_h), (span_start + 0.16, pos_perp, open_h * 0.5), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_TrimR", (0.04, WALL_D + 0.08, open_h), (span_end - 0.16, pos_perp, open_h * 0.5), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Lintel", (span, WALL_D + 0.01, lintel_h), (mid, pos_perp, open_h + lintel_h * 0.5), panel_mat, bevel=0.003)
        arch_box(f"{tag}_LintelBrass", (span, WALL_D + 0.08, 0.07), (mid, pos_perp, open_h + 0.02), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Cap", (span, WALL_D + 0.02, 0.06), (mid, pos_perp, WALL_H - 0.03), mats["WallCapMatte"], bevel=0.002)
    else:
        arch_box(f"{tag}_JambL", (WALL_D + 0.06, 0.14, open_h), (pos_perp, span_start + 0.07, open_h * 0.5), mats["MahoganyWood"], bevel=0.004)
        arch_box(f"{tag}_JambR", (WALL_D + 0.06, 0.14, open_h), (pos_perp, span_end - 0.07, open_h * 0.5), mats["MahoganyWood"], bevel=0.004)
        arch_box(f"{tag}_TrimL", (WALL_D + 0.08, 0.04, open_h), (pos_perp, span_start + 0.16, open_h * 0.5), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_TrimR", (WALL_D + 0.08, 0.04, open_h), (pos_perp, span_end - 0.16, open_h * 0.5), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Lintel", (WALL_D + 0.01, span, lintel_h), (pos_perp, mid, open_h + lintel_h * 0.5), panel_mat, bevel=0.003)
        arch_box(f"{tag}_LintelBrass", (WALL_D + 0.08, span, 0.07), (pos_perp, mid, open_h + 0.02), mats["BrushedBrass"], bevel=0.003)
        arch_box(f"{tag}_Cap", (WALL_D + 0.02, span, 0.06), (pos_perp, mid, WALL_H - 0.03), mats["WallCapMatte"], bevel=0.002)


def export_glb(filename: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / filename
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"Exportado: {path.name} ({path.stat().st_size} bytes)")


def build_shells() -> None:
    # 1. RoomBurgundy (10x8 m, Y_bl = +4 norte, -4 sur)
    clear_scene(); m = get_mats()
    add_wall_segment("BN_L", -5.125, 0.0, 4.0, "x", m["VelvetBurgundy"], m)
    add_wall_segment("BN_R", 2.0, 5.125, 4.0, "x", m["VelvetBurgundy"], m)
    add_arch_lintel("ArchOffice", 0.0, 2.0, 4.0, "x", m["VelvetBurgundy"], m)

    add_wall_segment("BW_S", -3.875, -1.0, -5.0, "y", m["VelvetBurgundy"], m)
    add_wall_segment("BW_N", 1.0, 3.875, -5.0, "y", m["VelvetBurgundy"], m)
    add_arch_lintel("ArchEmerald", -1.0, 1.0, -5.0, "y", m["VelvetBurgundy"], m)

    add_wall_segment("BE_S", -3.875, 0.0, 5.0, "y", m["VelvetBurgundy"], m)
    add_wall_segment("BE_N", 2.0, 3.875, 5.0, "y", m["VelvetBurgundy"], m)
    add_arch_lintel("ArchGuard", 0.0, 2.0, 5.0, "y", m["VelvetBurgundy"], m)

    for px, py in ((-5.0, 4.0), (5.0, 4.0), (-5.0, -4.0), (5.0, -4.0)):
        add_pilaster(f"BPil_{px:.0f}_{py:.0f}", px, py, m)
    export_glb("room_burgundy_shell.glb")

    for suffix, h in (("cut", CUT_H), ("full", WALL_H)):
        clear_scene(); m = get_mats()
        add_wall_segment(f"BF_{suffix}", -4.835, 4.835, -4.0, "x", m["VelvetBurgundy"], m, height=h)
        export_glb(f"room_burgundy_front_{suffix}.glb")

    # 2. RoomEmerald (8x6 m, comparte pared este con WallW de Burdeos)
    clear_scene(); m = get_mats()
    add_wall_segment("EN", -4.125, 3.875, 3.0, "x", m["VelvetEmerald"], m)
    add_wall_segment("EW", -2.875, 2.875, -4.0, "y", m["VelvetEmerald"], m)
    for px, py in ((-4.0, 3.0), (-4.0, -3.0)):
        add_pilaster(f"EPil_{px:.0f}_{py:.0f}", px, py, m)
    export_glb("room_emerald_shell.glb")

    for suffix, h in (("cut", CUT_H), ("full", WALL_H)):
        clear_scene(); m = get_mats()
        add_wall_segment(f"EF_{suffix}", -3.835, 3.875, -3.0, "x", m["VelvetEmerald"], m, height=h)
        export_glb(f"room_emerald_front_{suffix}.glb")

    # 3. RoomOffice (8x6 m, comparte pared sur con WallN de Burdeos)
    clear_scene(); m = get_mats()
    add_wall_segment("ON_L", -4.125, -2.0, 3.0, "x", m["MahoganyWood"], m)
    add_wall_segment("ON_R", 0.0, 4.125, 3.0, "x", m["MahoganyWood"], m)
    add_wall_segment("OW", -2.875, 2.875, -4.0, "y", m["MahoganyWood"], m)
    add_wall_segment("OE", -2.875, 2.875, 4.0, "y", m["MahoganyWood"], m)
    for px, py in ((-4.0, 3.0), (4.0, 3.0)):
        add_pilaster(f"OPil_{px:.0f}_{py:.0f}", px, py, m)
    export_glb("room_office_shell.glb")

    # 4. RoomGuardBooth (5x4 m, muro norte continuo de 5 m sin solape!)
    clear_scene(); m = get_mats()
    add_wall_segment("GN", -2.375, 2.625, 2.0, "x", m["GuardWall"], m)
    add_wall_segment("GE", -1.875, 1.875, 2.5, "y", m["GuardWall"], m)
    for px, py in ((2.5, 2.0), (2.5, -2.0)):
        add_pilaster(f"GPil_{px:.0f}_{py:.0f}", px, py, m)
    export_glb("room_guard_shell.glb")

    for suffix, h in (("cut", CUT_H), ("full", WALL_H)):
        clear_scene(); m = get_mats()
        add_wall_segment(f"GF_{suffix}", -2.375, 2.335, -2.0, "x", m["GuardWall"], m, height=h)
        export_glb(f"room_guard_front_{suffix}.glb")


def build_refined_props() -> None:
    # Consola CCTV 1984 con carcasas CRT planas nítidas (ADIÓS efecto almohadón!)
    clear_scene(); m = get_mats()
    arch_box("DeskTop", (2.24, 0.92, 0.07), (0.0, 0.0, 0.785), m["MahoganyWood"], bevel=0.005)
    arch_box("DeskEdgeBrass", (2.26, 0.94, 0.025), (0.0, 0.0, 0.745), m["BrushedBrass"], bevel=0.003)
    for sx in (-1.00, 1.00):
        arch_box(f"Leg_{sx:.0f}", (0.08, 0.80, 0.74), (sx, 0.0, 0.37), m["DarkSteel"], bevel=0.004)
    arch_box("ModestyPanel", (1.92, 0.05, 0.56), (0.0, 0.32, 0.44), m["MahoganyWood"], bevel=0.004)
    # Teclado/panel de conmutación 1984 sobre la mesa
    arch_box("SwitcherBox", (0.76, 0.24, 0.06), (0.0, -0.26, 0.85), m["CrtBezel"], bevel=0.004)
    for i in range(6):
        arch_box(f"Key_{i}", (0.06, 0.06, 0.025), (-0.25 + i * 0.10, -0.26, 0.885), m["BrushedBrass"] if i % 2 == 0 else m["CrtChassis"], bevel=0.002)

    # 2 monitores CRT mirando hacia el sur de la garita (-Y Blender = +Z Godot)
    for idx, (sx, screen_key, yaw) in enumerate(((-0.56, "CrtScreenGreen", 0.14), (0.56, "CrtScreenAmber", -0.14))):
        parts: List[bpy.types.Object] = []
        parts.append(arch_box(f"CrtBody_{idx}", (0.66, 0.50, 0.54), (0.0, 0.0, 0.27), m["CrtChassis"], bevel=0.008))
        parts.append(arch_box(f"CrtBezel_{idx}", (0.62, 0.05, 0.48), (0.0, -0.24, 0.28), m["CrtBezel"], bevel=0.005))
        parts.append(arch_box(f"CrtScreen_{idx}", (0.49, 0.03, 0.35), (0.0, -0.255, 0.305), m[screen_key], bevel=0.003))
        for b in range(3):
            parts.append(smooth_cyl(f"CrtKnob_{idx}_{b}", 0.018, 0.016, 0.03, (-0.16 + b * 0.08, -0.27, 0.09), m["BrushedBrass"], segs=12, rot=(math.pi * 0.5, 0.0, 0.0)))
        bpy.context.view_layer.update()
        rot_m = Matrix.Rotation(yaw, 4, "Z")
        offset = Vector((sx, 0.06, 0.82))
        for p in parts:
            p.matrix_world = Matrix.Translation(offset) @ rot_m @ p.matrix_world
    collider_box("CctvDesk", (2.24, 0.92, 1.36), (0.0, 0.0, 0.68))
    export_glb("diorama_cctv_desk.glb")

    # Banco clásico de galería (terciopelo burdeos + caoba + latón)
    clear_scene(); m = get_mats()
    arch_box("BenchFrame", (1.56, 0.54, 0.08), (0.0, 0.0, 0.34), m["MahoganyWood"], bevel=0.005)
    arch_box("BenchTrim", (1.60, 0.58, 0.025), (0.0, 0.0, 0.39), m["BrushedBrass"], bevel=0.003)
    arch_box("BenchCushion", (1.52, 0.50, 0.11), (0.0, 0.0, 0.455), m["VelvetBurgundy"], bevel=0.018)
    for sx in (-0.66, 0.66):
        for sy in (-0.19, 0.19):
            arch_box(f"Leg_{sx:.1f}_{sy:.1f}", (0.07, 0.07, 0.30), (sx, sy, 0.15), m["MahoganyWood"], bevel=0.004)
            arch_box(f"Foot_{sx:.1f}_{sy:.1f}", (0.082, 0.082, 0.05), (sx, sy, 0.025), m["BrushedBrass"], bevel=0.003)
    collider_box("GalleryBench", (1.58, 0.56, 0.52), (0.0, 0.0, 0.26))
    export_glb("diorama_gallery_bench.glb")

    # Cordón de latón y terciopelo para flanquear la vitrina principal
    clear_scene(); m = get_mats()
    for sx in (-0.72, 0.72):
        smooth_cyl(f"Base_{sx:.1f}", 0.16, 0.12, 0.05, (sx, 0.0, 0.025), m["BrushedBrass"], segs=24)
        smooth_cyl(f"Post_{sx:.1f}", 0.024, 0.022, 0.86, (sx, 0.0, 0.46), m["BrushedBrass"], segs=18)
        smooth_cyl(f"Cap_{sx:.1f}", 0.044, 0.028, 0.06, (sx, 0.0, 0.90), m["BrushedBrass"], segs=18)
    # Cordón en catenaria suave entre (-0.72, 0, 0.80) y (0.72, 0, 0.80)
    curve_data = bpy.data.curves.new("RopeCurve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.022
    curve_data.bevel_resolution = 4
    spline = curve_data.splines.new("POLY")
    steps = 16
    spline.points.add(steps)
    for i in range(steps + 1):
        t = i / steps
        x = -0.72 + t * 1.44
        sag = math.sin(t * math.pi) * 0.22
        spline.points[i].co = (x, 0.0, 0.80 - sag, 1.0)
    rope_obj = bpy.data.objects.new("VelvetRope", curve_data)
    rope_obj.data.materials.append(m["CordBurgundy"])
    bpy.context.collection.objects.link(rope_obj)
    bpy.ops.object.select_all(action="DESELECT")
    rope_obj.select_set(True)
    bpy.context.view_layer.objects.active = rope_obj
    bpy.ops.object.convert(target="MESH")
    collider_box("StanchionRope", (1.60, 0.24, 0.92), (0.0, 0.0, 0.46))
    export_glb("diorama_stanchion_rope.glb")

    # Pedestal elegante para bustos y jarrones de Poly Haven
    clear_scene(); m = get_mats()
    arch_box("PedBase", (0.56, 0.56, 0.10), (0.0, 0.0, 0.05), m["MarbleDark"], bevel=0.005)
    arch_box("PedBrassL", (0.50, 0.50, 0.04), (0.0, 0.0, 0.12), m["BrushedBrass"], bevel=0.003)
    arch_box("PedShaft", (0.44, 0.44, 0.78), (0.0, 0.0, 0.53), m["MahoganyWood"], bevel=0.005)
    arch_box("PedBrassT", (0.52, 0.52, 0.035), (0.0, 0.0, 0.935), m["BrushedBrass"], bevel=0.003)
    arch_box("PedTop", (0.54, 0.54, 0.07), (0.0, 0.0, 0.985), m["MarbleCream"], bevel=0.005)
    collider_box("Pedestal", (0.56, 0.56, 1.02), (0.0, 0.0, 0.51))
    export_glb("diorama_pedestal.glb")

    # Aplique mural de latón con doble tulipa cálida (pivote en pared Y=0, frente -Y Bl = +Z Gd)
    clear_scene(); m = get_mats()
    arch_box("Backplate", (0.14, 0.03, 0.26), (0.0, -0.015, 0.0), m["BrushedBrass"], bevel=0.004)
    for sx in (-0.11, 0.11):
        smooth_cyl(f"Arm_{sx:.2f}", 0.012, 0.012, 0.12, (sx * 0.5, -0.075, -0.02), m["BrushedBrass"], segs=10, rot=(math.pi * 0.5, 0.0, sx * 2.5))
        smooth_cyl(f"Holder_{sx:.2f}", 0.028, 0.022, 0.04, (sx, -0.12, 0.01), m["BrushedBrass"], segs=12)
        smooth_cyl(f"Shade_{sx:.2f}", 0.042, 0.068, 0.12, (sx, -0.12, 0.09), m["SconceGlow"], segs=16)
    export_glb("diorama_wall_sconce.glb")


def main() -> None:
    build_shells()
    build_refined_props()
    print(f"Arquitectura continua y props refinados listos en {OUT_DIR}")


if __name__ == "__main__":
    main()
