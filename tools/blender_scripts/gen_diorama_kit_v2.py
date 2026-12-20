#!/usr/bin/env python3
"""Genera el kit modular 3D «Terciopelo y Latón» (Visión 2.0) en assets/models/diorama_v2/.

Convenciones (regla 02 / docs/gdd/art_style.md):
- 1 unidad Blender = 1 m Godot (export_yup=True, export_apply=True).
- Pivote bottom_center (centro XY en 0, mínimo Z en 0).
- Acabado PBR estilizado suave (biseles limpios, materiales Principled BSDF con
  texturas de assets/textures/velvet_brass/).
- Colisiones estáticas con sufijo -colonly.

Uso: blender -b -P tools/blender_scripts/gen_diorama_kit_v2.py
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, Optional, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
TEX_DIR = ROOT / "assets" / "textures" / "velvet_brass"
OUT_DIR = ROOT / "assets" / "models" / "diorama_v2"


def hex_rgba(value: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    c = value.lstrip("#")
    def srgb_to_linear(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    vals = [srgb_to_linear(int(c[i : i + 2], 16) / 255.0) for i in (0, 2, 4)]
    return (vals[0], vals[1], vals[2], alpha)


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
    normal_strength: float = 0.7,
    alpha: float = 1.0,
    emission_hex: Optional[str] = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color_hex, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if tex_prefix:
        albedo_p = TEX_DIR / f"{tex_prefix}_albedo.png"
        rough_p = TEX_DIR / f"{tex_prefix}_roughness.png"
        norm_p = TEX_DIR / f"{tex_prefix}_normal.png"
        if albedo_p.exists():
            n_alb = nt.nodes.new("ShaderNodeTexImage")
            n_alb.image = load_image(albedo_p, "sRGB")
            nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])
        if rough_p.exists():
            n_rgh = nt.nodes.new("ShaderNodeTexImage")
            n_rgh.image = load_image(rough_p, "Non-Color")
            nt.links.new(n_rgh.outputs["Color"], bsdf.inputs["Roughness"])
        if norm_p.exists():
            n_nrm = nt.nodes.new("ShaderNodeTexImage")
            n_nrm.image = load_image(norm_p, "Non-Color")
            n_map = nt.nodes.new("ShaderNodeNormalMap")
            n_map.inputs["Strength"].default_value = normal_strength
            nt.links.new(n_nrm.outputs["Color"], n_map.inputs["Color"])
            nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emission_hex, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def get_materials() -> Dict[str, bpy.types.Material]:
    return {
        "VelvetBurgundy": make_pbr_mat("VelvetBurgundy", "velvet_burgundy", "#5a1628", 0.86, 0.0, 0.65),
        "VelvetEmerald": make_pbr_mat("VelvetEmerald", "velvet_emerald", "#1d3636", 0.86, 0.0, 0.65),
        "MahoganyWood": make_pbr_mat("MahoganyWood", "mahogany_wood", "#2a1610", 0.36, 0.0, 0.60),
        "BrushedBrass": make_pbr_mat("BrushedBrass", "brushed_brass", "#d8ae52", 0.24, 0.90, 0.40),
        "GuardWall": make_pbr_mat("GuardWall", None, "#26324d", 0.72, 0.05),
        "WallCapMatte": make_pbr_mat("WallCapMatte", None, "#0d0f17", 0.95, 0.0),
        "MarbleCream": make_pbr_mat("MarbleCream", None, "#dfd6c5", 0.24, 0.0),
        "MarbleDark": make_pbr_mat("MarbleDark", None, "#161d33", 0.22, 0.0),
        "VitrineGlass": make_pbr_mat("VitrineGlass", None, "#dce8f5", 0.14, 0.05, alpha=0.085),
        "GoldPrize": make_pbr_mat("GoldPrize", "brushed_brass", "#f4ca64", 0.16, 0.96, 0.25, emission_hex="#ffd682", emission_strength=0.18),
        "LeatherBurgundy": make_pbr_mat("LeatherBurgundy", None, "#4f1826", 0.50, 0.0),
        "CreamPaper": make_pbr_mat("CreamPaper", None, "#f2e8d0", 0.78, 0.0),
        "CrtChassis": make_pbr_mat("CrtChassis", None, "#3a3630", 0.58, 0.10),
        "CrtScreenGreen": make_pbr_mat("CrtScreenGreen", None, "#1e3a2d", 0.18, 0.0, emission_hex="#6ee6a0", emission_strength=1.4),
        "CrtScreenAmber": make_pbr_mat("CrtScreenAmber", None, "#3d2c16", 0.18, 0.0, emission_hex="#ffba5a", emission_strength=1.2),
        "PilotAmber": make_pbr_mat("PilotAmber", None, "#ffb84d", 0.20, 0.0, emission_hex="#ffd682", emission_strength=2.2),
        "DarkSteel": make_pbr_mat("DarkSteel", None, "#202430", 0.42, 0.80),
        "CanvasPlaceholder": make_pbr_mat("CanvasPlaceholder", None, "#282230", 0.75, 0.0),
        "LampGlowWarm": make_pbr_mat("LampGlowWarm", None, "#ffebba", 0.15, 0.0, emission_hex="#ffd682", emission_strength=1.8),
    }


def apply_box_uv(bm: bmesh.types.BMesh, scale: float = 0.5) -> None:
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


def create_beveled_box(
    name: str,
    size: Tuple[float, float, float],
    center: Tuple[float, float, float],
    mat: bpy.types.Material,
    bevel: float = 0.01,
    segments: int = 2,
    uv_scale: float = 0.5,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        max_b = min(size) * 0.12
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, max_b),
            segments=segments,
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
    for poly in obj.data.polygons:
        poly.use_smooth = False
    bpy.context.collection.objects.link(obj)
    return obj


def create_collider(name: str, size: Tuple[float, float, float], center: Tuple[float, float, float]) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}-colonly")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}-colonly", mesh)
    obj.location = Vector(center)
    bpy.context.collection.objects.link(obj)
    return obj


def create_cylinder(
    name: str,
    radius1: float,
    radius2: float,
    depth: float,
    center: Tuple[float, float, float],
    mat: bpy.types.Material,
    segs: int = 24,
    rot: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    bm.normal_update()
    apply_box_uv(bm, scale=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bpy.context.collection.objects.link(obj)
    return obj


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
    print(f"Exportado: {path} ({path.stat().st_size} bytes)")


def build_wall(filename: str, panel_mat_key: str, height: float = 2.8, width: float = 2.0, depth: float = 0.25) -> None:
    clear_scene()
    mats = get_materials()
    # Zócalo caoba 0.55 m (en Blender: X=ancho, Y=grosor, Z=altura)
    create_beveled_box("Plinth", (width, depth + 0.02, 0.55), (0.0, 0.0, 0.275), mats["MahoganyWood"], bevel=0.008)
    # Moldura de latón sobre el zócalo
    create_beveled_box("BrassDado", (width, depth + 0.045, 0.055), (0.0, 0.0, 0.555), mats["BrushedBrass"], bevel=0.006)
    if height > 0.6:
        panel_h = height - 0.58 - 0.14
        panel_z = 0.58 + panel_h * 0.5
        create_beveled_box("WallPanel", (width, depth, panel_h), (0.0, 0.0, panel_z), mats[panel_mat_key], bevel=0.006, uv_scale=0.45)
        # Cornisa superior de latón fino
        create_beveled_box("BrassCornice", (width, depth + 0.04, 0.08), (0.0, 0.0, height - 0.10), mats["BrushedBrass"], bevel=0.006)
    # Tapa superior negro mate limpia (maqueta seccionada)
    cap_h = 0.06
    create_beveled_box("WallCap", (width, depth + 0.01, cap_h), (0.0, 0.0, height - cap_h * 0.5), mats["WallCapMatte"], bevel=0.004)
    create_collider("Wall", (width, depth, height), (0.0, 0.0, height * 0.5))
    export_glb(filename)


def build_archway(filename: str = "diorama_archway.glb") -> None:
    clear_scene()
    mats = get_materials()
    w, h, d = 2.0, 2.8, 0.25
    jamb_w = 0.20
    open_h = 2.22
    for side, sx in (("L", -w * 0.5 + jamb_w * 0.5), ("R", w * 0.5 - jamb_w * 0.5)):
        create_beveled_box(f"Jamb_{side}", (jamb_w, d + 0.05, h - 0.06), (sx, 0.0, (h - 0.06) * 0.5), mats["MahoganyWood"], bevel=0.01)
        create_beveled_box(f"JambTrim_{side}", (0.035, d + 0.08, open_h), (sx + (0.085 if side == "L" else -0.085), 0.0, open_h * 0.5), mats["BrushedBrass"], bevel=0.005)
        create_collider(f"ArchJamb_{side}", (jamb_w, d, h), (sx, 0.0, h * 0.5))
    lintel_h = h - open_h - 0.06
    create_beveled_box("Lintel", (w, d + 0.02, lintel_h), (0.0, 0.0, open_h + lintel_h * 0.5), mats["VelvetBurgundy"], bevel=0.006)
    create_beveled_box("LintelBrass", (w - 0.08, d + 0.08, 0.07), (0.0, 0.0, open_h + 0.02), mats["BrushedBrass"], bevel=0.006)
    create_beveled_box("ArchCap", (w, d + 0.02, 0.06), (0.0, 0.0, h - 0.03), mats["WallCapMatte"], bevel=0.004)
    export_glb(filename)


def build_exit_door(filename: str = "diorama_exit_door.glb") -> None:
    clear_scene()
    mats = get_materials()
    w, h, d = 2.0, 2.8, 0.25
    # Marco exterior de caoba
    create_beveled_box("FrameL", (0.24, d + 0.04, h - 0.06), (-0.88, 0.0, (h - 0.06) * 0.5), mats["MahoganyWood"], bevel=0.01)
    create_beveled_box("FrameR", (0.24, d + 0.04, h - 0.06), (0.88, 0.0, (h - 0.06) * 0.5), mats["MahoganyWood"], bevel=0.01)
    create_beveled_box("FrameTop", (w, d + 0.04, 0.56), (0.0, 0.0, h - 0.34), mats["MahoganyWood"], bevel=0.01)
    create_beveled_box("DoorCap", (w, d + 0.02, 0.06), (0.0, 0.0, h - 0.03), mats["WallCapMatte"], bevel=0.004)
    # Doble hoja de salida elegante con tiradores de latón y cristal superior
    for side, sx in (("L", -0.37), ("R", 0.37)):
        create_beveled_box(f"Leaf_{side}", (0.72, 0.10, 2.18), (sx, 0.0, 1.09), mats["MahoganyWood"], bevel=0.008)
        create_beveled_box(f"LeafFrame_{side}", (0.52, 0.115, 0.76), (sx, 0.0, 1.56), mats["BrushedBrass"], bevel=0.004)
        create_beveled_box(f"LeafInset_{side}", (0.44, 0.125, 0.68), (sx, 0.0, 1.56), mats["VitrineGlass"], bevel=0.004)
        hx = sx + (0.26 if side == "L" else -0.26)
        create_cylinder(f"Handle_{side}", 0.022, 0.022, 0.38, (hx, 0.09, 1.02), mats["BrushedBrass"], segs=16)
        create_cylinder(f"HandleBack_{side}", 0.022, 0.022, 0.38, (hx, -0.09, 1.02), mats["BrushedBrass"], segs=16)
    create_collider("ExitDoor", (w, d, h), (0.0, 0.0, h * 0.5))
    export_glb(filename)


def build_curtain_hide(filename: str = "diorama_curtain_hide.glb") -> None:
    clear_scene()
    mats = get_materials()
    # Barra superior y remates de latón
    create_cylinder("Rod", 0.024, 0.024, 1.66, (0.0, 0.0, 2.30), mats["BrushedBrass"], segs=16, rot=(0.0, math.pi * 0.5, 0.0))
    for sx in (-0.85, 0.85):
        create_cylinder(f"Finial_{sx:.1f}", 0.045, 0.02, 0.08, (sx, 0.0, 2.30), mats["BrushedBrass"], segs=16, rot=(0.0, math.pi * 0.5, 0.0))

    # Malla de cortina pesada con pliegues senoidales suaves
    mesh = bpy.data.meshes.new("CurtainVelvet")
    bm = bmesh.new()
    nx, nz = 36, 18
    width, height = 1.56, 2.28
    verts = []
    for j in range(nz + 1):
        vz = j / nz
        z = vz * height
        flare = 1.0 + (1.0 - vz) * 0.25
        row = []
        for i in range(nx + 1):
            vx = i / nx
            x = (vx - 0.5) * width
            wave = math.sin(vx * math.pi * 9.0) * 0.095 * flare + math.cos(vx * math.pi * 4.5) * 0.03
            y = wave - 0.03 * (1.0 - vz)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    uv_layer = bm.loops.layers.uv.verify()
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.loops[0][uv_layer].uv = (i / nx * 1.5, j / nz * 1.5)
            f.loops[1][uv_layer].uv = ((i + 1) / nx * 1.5, j / nz * 1.5)
            f.loops[2][uv_layer].uv = ((i + 1) / nx * 1.5, (j + 1) / nz * 1.5)
            f.loops[3][uv_layer].uv = (i / nx * 1.5, (j + 1) / nz * 1.5)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.03)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    curt = bpy.data.objects.new("CurtainVelvet", mesh)
    curt.data.materials.append(mats["VelvetBurgundy"])
    for poly in curt.data.polygons:
        poly.use_smooth = True
    bpy.context.collection.objects.link(curt)

    # Cuerda dorada lateral
    create_cylinder("TieBack", 0.025, 0.025, 0.42, (0.0, 0.13, 0.92), mats["BrushedBrass"], segs=12, rot=(0.0, math.pi * 0.5, 0.0))
    export_glb(filename)


def build_vitrine_masterpiece(filename: str = "diorama_vitrine_masterpiece.glb") -> None:
    clear_scene()
    mats = get_materials()
    # Peana escalonada mármol oscuro + caoba + borde latón (Blender Z-up)
    create_beveled_box("BaseLower", (1.30, 1.30, 0.14), (0.0, 0.0, 0.07), mats["MarbleDark"], bevel=0.015)
    create_beveled_box("BaseCore", (1.06, 1.06, 0.78), (0.0, 0.0, 0.53), mats["MahoganyWood"], bevel=0.015)
    create_beveled_box("BaseBrassLow", (1.12, 1.12, 0.05), (0.0, 0.0, 0.16), mats["BrushedBrass"], bevel=0.008)
    create_beveled_box("BaseTopMarble", (1.20, 1.20, 0.09), (0.0, 0.0, 0.96), mats["MarbleCream"], bevel=0.012)
    create_beveled_box("BaseBrassTop", (1.22, 1.22, 0.045), (0.0, 0.0, 1.02), mats["BrushedBrass"], bevel=0.006)
    # Cojín de terciopelo burdeos dentro
    create_beveled_box("Cushion", (0.68, 0.68, 0.09), (0.0, 0.0, 1.085), mats["VelvetBurgundy"], bevel=0.025, segments=3)

    # Urna de cristal con montantes finos de latón
    gh = 1.00
    gz0 = 1.04
    g_half = 0.52
    for sx in (-g_half, g_half):
        for sy in (-g_half, g_half):
            create_beveled_box(f"Post_{sx:.1f}_{sy:.1f}", (0.035, 0.035, gh), (sx, sy, gz0 + gh * 0.5), mats["BrushedBrass"], bevel=0.004)
    for sy in (-g_half, g_half):
        create_beveled_box(f"RailX_{sy:.1f}", (g_half * 2 + 0.04, 0.035, 0.035), (0.0, sy, gz0 + gh), mats["BrushedBrass"], bevel=0.004)
    for sx in (-g_half, g_half):
        create_beveled_box(f"RailY_{sx:.1f}", (0.035, g_half * 2 + 0.04, 0.035), (sx, 0.0, gz0 + gh), mats["BrushedBrass"], bevel=0.004)
    create_beveled_box("GlassUrn", (1.01, 1.01, 0.97), (0.0, 0.0, gz0 + 0.49), mats["VitrineGlass"], bevel=0.005)

    # Pieza Maestra: cáliz/corona art-decó dorada de alto contraste
    create_cylinder("PrizeFoot", 0.17, 0.09, 0.12, (0.0, 0.0, 1.19), mats["GoldPrize"], segs=24)
    create_cylinder("PrizeStem", 0.045, 0.055, 0.22, (0.0, 0.0, 1.36), mats["GoldPrize"], segs=20)
    create_cylinder("PrizeCup", 0.10, 0.22, 0.28, (0.0, 0.0, 1.60), mats["GoldPrize"], segs=24)
    create_cylinder("PrizeRim", 0.23, 0.20, 0.05, (0.0, 0.0, 1.75), mats["BrushedBrass"], segs=24)
    # Joya / gema facetada flotando sobre el cáliz
    mesh = bpy.data.meshes.new("PrizeGem")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.11, matrix=Matrix.Diagonal((1.0, 1.0, 1.45, 1.0)))
    bm.to_mesh(mesh)
    bm.free()
    gem = bpy.data.objects.new("PrizeGem", mesh)
    gem.location = Vector((0.0, 0.0, 1.84))
    gem.data.materials.append(mats["GoldPrize"])
    bpy.context.collection.objects.link(gem)

    create_collider("Vitrine", (1.28, 1.28, 2.05), (0.0, 0.0, 1.025))
    export_glb(filename)


def build_security_node(filename: str = "diorama_security_node.glb") -> None:
    clear_scene()
    mats = get_materials()
    create_beveled_box("SecBase", (0.72, 0.68, 0.10), (0.0, 0.0, 0.05), mats["MarbleDark"], bevel=0.012)
    create_beveled_box("SecBody", (0.60, 0.56, 0.90), (0.0, 0.0, 0.55), mats["MahoganyWood"], bevel=0.014)
    create_beveled_box("SecBrassBand", (0.64, 0.60, 0.05), (0.0, 0.0, 0.98), mats["BrushedBrass"], bevel=0.008)
    # Consola inclinada de 1984 con dial analógico y piloto cálido
    panel = create_beveled_box("SecPanel", (0.58, 0.44, 0.14), (0.0, 0.02, 1.08), mats["DarkSteel"], bevel=0.010)
    panel.rotation_euler = (math.radians(-26.0), 0.0, 0.0)
    create_cylinder("SecDial", 0.11, 0.11, 0.05, (0.0, 0.10, 1.17), mats["BrushedBrass"], segs=24, rot=(math.radians(64.0), 0.0, 0.0))
    create_cylinder("SecDialFace", 0.075, 0.075, 0.055, (0.0, 0.105, 1.174), mats["CreamPaper"], segs=20, rot=(math.radians(64.0), 0.0, 0.0))
    create_cylinder("SecPilot", 0.042, 0.036, 0.07, (0.18, -0.06, 1.20), mats["PilotAmber"], segs=16)
    create_collider("SecurityNode", (0.72, 0.68, 1.25), (0.0, 0.0, 0.625))
    export_glb(filename)


def build_cctv_desk(filename: str = "diorama_cctv_desk.glb") -> None:
    clear_scene()
    mats = get_materials()
    # Mesa de madera (Blender Z-up)
    create_beveled_box("DeskTop", (2.20, 0.90, 0.08), (0.0, 0.0, 0.78), mats["MahoganyWood"], bevel=0.012)
    for sx in (-0.98, 0.98):
        create_beveled_box(f"DeskLeg_{sx:.1f}", (0.10, 0.80, 0.76), (sx, 0.0, 0.38), mats["DarkSteel"], bevel=0.010)
    create_beveled_box("DeskBack", (1.92, 0.06, 0.56), (0.0, -0.34, 0.44), mats["MahoganyWood"], bevel=0.008)
    # 2 monitores CRT vintage de 1984
    for idx, (sx, screen_mat, yaw) in enumerate(((-0.52, "CrtScreenGreen", -0.14), (0.52, "CrtScreenAmber", 0.14))):
        body = create_beveled_box(f"Crt_{idx}", (0.64, 0.52, 0.52), (sx, -0.04, 1.08), mats["CrtChassis"], bevel=0.025, segments=2)
        body.rotation_euler = (0.0, 0.0, yaw)
        scr = create_beveled_box(f"CrtScr_{idx}", (0.50, 0.05, 0.36), (sx + math.sin(yaw) * 0.25, -0.04 + math.cos(yaw) * 0.25, 1.09), mats[screen_mat], bevel=0.008)
        scr.rotation_euler = (0.0, 0.0, yaw)
    create_collider("CctvDesk", (2.20, 0.90, 1.34), (0.0, 0.0, 0.67))
    export_glb(filename)


def build_director_desk(filename: str = "diorama_director_desk.glb") -> None:
    clear_scene()
    mats = get_materials()
    create_beveled_box("DirTop", (2.00, 0.95, 0.09), (0.0, 0.0, 0.78), mats["MahoganyWood"], bevel=0.014)
    create_beveled_box("DirLeather", (1.42, 0.66, 0.02), (0.0, 0.0, 0.83), mats["LeatherBurgundy"], bevel=0.004)
    for side, sx in (("L", -0.72), ("R", 0.72)):
        create_beveled_box(f"Pedestal_{side}", (0.48, 0.82, 0.74), (sx, 0.0, 0.37), mats["MahoganyWood"], bevel=0.012)
        for z in (0.24, 0.54):
            create_beveled_box(f"Pull_{side}_{z:.2f}", (0.14, 0.03, 0.025), (sx, 0.42, z), mats["BrushedBrass"], bevel=0.004)
    # Flexo de latón con pantalla cálida
    create_cylinder("LampBase", 0.11, 0.09, 0.04, (0.64, -0.18, 0.84), mats["BrushedBrass"], segs=20)
    create_cylinder("LampStem", 0.018, 0.018, 0.36, (0.64, -0.18, 1.02), mats["BrushedBrass"], segs=12)
    create_cylinder("LampShade", 0.15, 0.08, 0.13, (0.58, -0.12, 1.18), mats["BrushedBrass"], segs=20, rot=(0.25, -0.25, 0.0))
    create_cylinder("LampBulb", 0.07, 0.07, 0.04, (0.58, -0.12, 1.12), mats["LampGlowWarm"], segs=14)
    # Carpeta crema de documentos sobre el escritorio
    create_beveled_box("Folder", (0.34, 0.26, 0.02), (-0.18, 0.05, 0.85), mats["CreamPaper"], bevel=0.003)
    create_collider("DirectorDesk", (2.00, 0.95, 1.25), (0.0, 0.0, 0.625))
    export_glb(filename)


def build_painting_frame(filename: str = "diorama_painting_frame.glb") -> None:
    clear_scene()
    mats = get_materials()
    w, h = 1.62, 1.18
    t = 0.09
    d = 0.08
    create_beveled_box("FrameTop", (w, d, t), (0.0, d * 0.5, h * 0.5 - t * 0.5), mats["BrushedBrass"], bevel=0.012)
    create_beveled_box("FrameBot", (w, d, t), (0.0, d * 0.5, -h * 0.5 + t * 0.5), mats["BrushedBrass"], bevel=0.012)
    create_beveled_box("FrameL", (t, d, h - t * 2), (-w * 0.5 + t * 0.5, d * 0.5, 0.0), mats["BrushedBrass"], bevel=0.012)
    create_beveled_box("FrameR", (t, d, h - t * 2), (w * 0.5 - t * 0.5, d * 0.5, 0.0), mats["BrushedBrass"], bevel=0.012)
    # Lienzo plano orientado hacia +Y en Blender (+Z en Godot)
    mesh = bpy.data.meshes.new("Canvas")
    bm = bmesh.new()
    cw, ch = (w - t * 1.8) * 0.5, (h - t * 1.8) * 0.5
    v0 = bm.verts.new((-cw, 0.055, -ch))
    v1 = bm.verts.new((cw, 0.055, -ch))
    v2 = bm.verts.new((cw, 0.055, ch))
    v3 = bm.verts.new((-cw, 0.055, ch))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.verify()
    f.loops[0][uv_layer].uv = (0.0, 0.0)
    f.loops[1][uv_layer].uv = (1.0, 0.0)
    f.loops[2][uv_layer].uv = (1.0, 1.0)
    f.loops[3][uv_layer].uv = (0.0, 1.0)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    canvas = bpy.data.objects.new("Canvas", mesh)
    canvas.data.materials.append(mats["CanvasPlaceholder"])
    bpy.context.collection.objects.link(canvas)
    export_glb(filename)


def main() -> None:
    build_wall("diorama_wall_burgundy.glb", "VelvetBurgundy", height=2.8)
    build_wall("diorama_wall_emerald.glb", "VelvetEmerald", height=2.8)
    build_wall("diorama_wall_office.glb", "MahoganyWood", height=2.8)
    build_wall("diorama_wall_guard.glb", "GuardWall", height=2.8)
    build_wall("diorama_wall_cut.glb", "VelvetBurgundy", height=0.55)
    build_archway("diorama_archway.glb")
    build_exit_door("diorama_exit_door.glb")
    build_curtain_hide("diorama_curtain_hide.glb")
    build_vitrine_masterpiece("diorama_vitrine_masterpiece.glb")
    build_security_node("diorama_security_node.glb")
    build_cctv_desk("diorama_cctv_desk.glb")
    build_director_desk("diorama_director_desk.glb")
    build_painting_frame("diorama_painting_frame.glb")
    print(f"Kit diorama_v2 listo en {OUT_DIR}")


if __name__ == "__main__":
    main()
