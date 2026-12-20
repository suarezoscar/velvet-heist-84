#!/usr/bin/env python3
"""Genera texturas PBR estilizadas suaves (512x512, sin costuras) para el kit
«Terciopelo y Latón» de la Visión 2.0 (assets/textures/velvet_brass/).

Uso: python3 tools/blender_scripts/gen_diorama_textures_v2.py
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[2] / "assets" / "textures" / "velvet_brass"
SIZE = 512


def hex_rgb(value: str) -> np.ndarray:
    c = value.lstrip("#")
    return np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def tileable_fbm(rng: np.random.Generator, octaves: int = 4, base_freq: int = 4) -> np.ndarray:
    """Ruido periódico 2D suave generado en el dominio de frecuencias para garantizar tile perfecto."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    acc = np.zeros((SIZE, SIZE), dtype=np.float32)
    amp = 1.0
    total_amp = 0.0
    for oc in range(octaves):
        freq = base_freq * (2**oc)
        layer = np.zeros((SIZE, SIZE), dtype=np.float32)
        for _ in range(4):
            kx = int(rng.integers(1, freq + 1)) * int(rng.choice([-1, 1]))
            ky = int(rng.integers(1, freq + 1)) * int(rng.choice([-1, 1]))
            phase = float(rng.uniform(0.0, 2.0 * np.pi))
            layer += np.sin(2.0 * np.pi * (kx * xx + ky * yy) + phase)
        acc += (layer / 4.0) * amp
        total_amp += amp
        amp *= 0.5
    acc = acc / max(total_amp, 1e-6)
    acc = (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)
    return acc


def height_to_normal(height: np.ndarray, strength: float = 1.5) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y normal
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr(name: str, albedo: np.ndarray, rough: np.ndarray, height: np.ndarray, normal_strength: float = 1.2) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(albedo * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(OUT_DIR / f"{name}_albedo.png")
    Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), mode="L").save(OUT_DIR / f"{name}_roughness.png")
    Image.fromarray(height_to_normal(height, normal_strength), mode="RGB").save(OUT_DIR / f"{name}_normal.png")


def make_parquet_herringbone(rng: np.random.Generator) -> None:
    base = hex_rgb("#5c3422")
    dark = hex_rgb("#3e2114")
    warm = hex_rgb("#73422b")
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE

    # Patrón de espiga periódica limpia (4x4 repeticiones)
    u = xx * 4.0
    v = yy * 4.0
    ui = np.floor(u).astype(np.int32)
    uf = u - ui
    zig = (ui % 2 == 0).astype(np.float32)
    coord_along = v + (uf - 0.5) * (1.0 - 2.0 * zig) * 0.65
    plank_id = np.floor(coord_along * 4.0)
    plank_f = (coord_along * 4.0) - plank_id

    grain_u = tileable_fbm(rng, octaves=4, base_freq=3)
    fine = np.sin((uf * 2.0 + zig * 0.3) * 2.0 * np.pi * 6.0 + grain_u * 4.0) * 0.5 + 0.5

    # Variación sutil por tablilla
    h_idx = ((ui * 73 + plank_id.astype(np.int32) * 37) & 255).astype(np.float32) / 255.0
    seam_x = np.minimum(uf, 1.0 - uf)
    seam_y = np.minimum(plank_f, 1.0 - plank_f)
    seam = np.clip(np.minimum(seam_x * 32.0, seam_y * 24.0), 0.0, 1.0)

    tone = dark[None, None, :] * (1.0 - h_idx[:, :, None]) + warm[None, None, :] * h_idx[:, :, None]
    albedo = base[None, None, :] * 0.52 + tone * 0.48
    albedo *= (0.90 + 0.14 * fine[:, :, None])
    albedo = albedo * (0.58 + 0.42 * seam[:, :, None])

    rough = 0.36 + 0.10 * (1.0 - seam) + 0.05 * (1.0 - fine)
    height = seam * 0.85 + fine * 0.15
    save_pbr("parquet_herringbone", albedo, rough, height, normal_strength=2.2)


def make_marble_gallery(rng: np.random.Generator) -> None:
    cream = hex_rgb("#ddd4c2")
    cream_vein = hex_rgb("#b8ad98")
    navy = hex_rgb("#1c2640")
    navy_vein = hex_rgb("#31426b")

    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    gx = (xx * 4.0) % 1.0
    gy = (yy * 4.0) % 1.0
    checker = ((np.floor(xx * 4.0) + np.floor(yy * 4.0)) % 2 == 0).astype(np.float32)

    noise = tileable_fbm(rng, octaves=5, base_freq=3)
    vein = np.abs(np.sin((xx * 2.0 + yy * 1.5 + noise * 1.65) * 2.0 * np.pi))
    vein = np.power(1.0 - vein, 5.0)

    c_tile = cream[None, None, :] * (1.0 - vein[:, :, None] * 0.55) + cream_vein[None, None, :] * (vein[:, :, None] * 0.55)
    n_tile = navy[None, None, :] * (1.0 - vein[:, :, None] * 0.45) + navy_vein[None, None, :] * (vein[:, :, None] * 0.45)
    albedo = c_tile * checker[:, :, None] + n_tile * (1.0 - checker[:, :, None])

    edge = np.minimum(np.minimum(gx, 1.0 - gx), np.minimum(gy, 1.0 - gy))
    grout = np.clip(edge * 42.0, 0.0, 1.0)
    albedo = albedo * (0.62 + 0.38 * grout[:, :, None])

    rough = 0.22 + 0.08 * vein + 0.14 * (1.0 - grout)
    height = grout * 0.90 + (1.0 - vein) * 0.10
    save_pbr("marble_gallery", albedo, rough, height, normal_strength=1.4)


def make_velvet(name: str, main_hex: str, shadow_hex: str, sheen_hex: str, rng: np.random.Generator) -> None:
    main = hex_rgb(main_hex)
    shadow = hex_rgb(shadow_hex)
    sheen = hex_rgb(sheen_hex)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE

    soft = tileable_fbm(rng, octaves=4, base_freq=3)
    weave = (np.sin(xx * 2.0 * np.pi * 64.0) * np.sin(yy * 2.0 * np.pi * 64.0)) * 0.5 + 0.5
    nap = tileable_fbm(rng, octaves=3, base_freq=8)
    micro = 0.65 * soft + 0.20 * nap + 0.15 * weave

    albedo = shadow[None, None, :] * 0.28 + main[None, None, :] * 0.62 + sheen[None, None, :] * (micro[:, :, None] * 0.22)
    rough = 0.82 + 0.10 * (1.0 - micro)
    height = 0.70 * soft + 0.30 * weave
    save_pbr(name, albedo, rough, height, normal_strength=0.9)


def make_mahogany(rng: np.random.Generator) -> None:
    base = hex_rgb("#2a1610")
    highlight = hex_rgb("#4d2a1d")
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE

    noise = tileable_fbm(rng, octaves=4, base_freq=3)
    rings = np.sin((xx * 8.0 + noise * 1.4 + np.sin(yy * 2.0 * np.pi * 2.0) * 0.15) * 2.0 * np.pi) * 0.5 + 0.5
    pores = tileable_fbm(rng, octaves=3, base_freq=10)
    mix = 0.68 * rings + 0.32 * pores

    albedo = base[None, None, :] * (1.0 - mix[:, :, None] * 0.55) + highlight[None, None, :] * (mix[:, :, None] * 0.55)
    rough = 0.32 + 0.10 * (1.0 - rings)
    height = 0.65 * rings + 0.35 * pores
    save_pbr("mahogany_wood", albedo, rough, height, normal_strength=1.1)


def make_brushed_brass(rng: np.random.Generator) -> None:
    base = hex_rgb("#d8ae52")
    dark = hex_rgb("#a88130")
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE

    streak = tileable_fbm(rng, octaves=3, base_freq=4)
    brush_lines = (np.sin(yy * 2.0 * np.pi * 96.0 + streak * 3.0) * 0.5 + 0.5) * 0.4 + streak * 0.6
    albedo = dark[None, None, :] * 0.22 + base[None, None, :] * (0.78 + 0.18 * brush_lines[:, :, None])
    rough = 0.22 + 0.08 * (1.0 - brush_lines)
    height = brush_lines
    save_pbr("brushed_brass", albedo, rough, height, normal_strength=0.65)


def make_guard_tile(rng: np.random.Generator) -> None:
    c1 = hex_rgb("#26324d")
    c2 = hex_rgb("#354463")
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    gx = (xx * 4.0) % 1.0
    gy = (yy * 4.0) % 1.0
    checker = ((np.floor(xx * 4.0) + np.floor(yy * 4.0)) % 2 == 0).astype(np.float32)
    speck = tileable_fbm(rng, octaves=4, base_freq=6)
    edge = np.minimum(np.minimum(gx, 1.0 - gx), np.minimum(gy, 1.0 - gy))
    grout = np.clip(edge * 38.0, 0.0, 1.0)

    albedo = (c1[None, None, :] * checker[:, :, None] + c2[None, None, :] * (1.0 - checker[:, :, None]))
    albedo *= (0.90 + 0.14 * speck[:, :, None])
    albedo *= (0.62 + 0.38 * grout[:, :, None])
    rough = 0.42 + 0.10 * speck + 0.16 * (1.0 - grout)
    height = grout * 0.85 + speck * 0.15
    save_pbr("guard_tile", albedo, rough, height, normal_strength=1.2)


def make_carpet_burgundy(rng: np.random.Generator) -> None:
    base = hex_rgb("#64182c")
    deep = hex_rgb("#3d0c19")
    gold = hex_rgb("#c79d46")
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    noise = tileable_fbm(rng, octaves=4, base_freq=6)

    # Sutil cenefa / rombo art-decó
    u = np.abs(((xx * 4.0) % 1.0) - 0.5)
    v = np.abs(((yy * 4.0) % 1.0) - 0.5)
    diamond = np.abs((u + v) - 0.42)
    line = np.clip(1.0 - diamond * 28.0, 0.0, 1.0)

    albedo = deep[None, None, :] * 0.25 + base[None, None, :] * (0.75 + 0.12 * noise[:, :, None])
    albedo = albedo * (1.0 - line[:, :, None] * 0.42) + gold[None, None, :] * (line[:, :, None] * 0.42)
    rough = 0.88 + 0.08 * (1.0 - noise)
    height = 0.55 * noise + 0.45 * line
    save_pbr("carpet_burgundy", albedo, rough, height, normal_strength=1.0)


def main() -> None:
    rng = np.random.default_rng(1984)
    make_parquet_herringbone(rng)
    make_marble_gallery(rng)
    make_velvet("velvet_burgundy", "#5a1628", "#330a15", "#8a2844", rng)
    make_velvet("velvet_emerald", "#1d3636", "#0e1f20", "#2f5756", rng)
    make_mahogany(rng)
    make_brushed_brass(rng)
    make_guard_tile(rng)
    make_carpet_burgundy(rng)
    print(f"Generadas {len(list(OUT_DIR.glob('*.png')))} texturas en {OUT_DIR}")


if __name__ == "__main__":
    main()
