---
name: asset
description: Flujo completo para crear o adaptar, validar y exportar un modelo 3D con Blender hacia Godot (kit modular, Poly Haven, IA 3D en pose T/A con permiso, exportación .glb, validación, captura visual en diorama e importación). Úsala siempre que haya que crear o corregir un modelo, textura, material, pivote, escala, colisión o animación, o exportar un .glb.
---
# /asset — pipeline de un asset 3D (Visión 2.0)

Lee primero `.agents/rules/02-blender-assets.md`. La ficha de cada asset sigue `references/asset-card.md`.

1. **Ficha**: confirma las medidas (m), el pivote, el presupuesto de triángulos, los materiales PBR, la colisión `-colonly` y el origen (`procedural`, `polyhaven`, `ai_3d`, `mixamo`). Escribe o actualiza `tools/blender_scripts/specs/<nombre>.json` con su bloque `source` (origen, URL o herramienta/prompt, licencia, autor).
2. **Producir**:
   - Kit modular y props «Terciopelo y Latón»: Blender (`bpy` o Blender MCP en vivo) con materiales PBR horneados o texturas CC0 de Poly Haven (`search_assets` / `import_asset`).
   - Personajes estilizados y piezas héroe: `generate_3d` en pose T/A (**siempre pidiendo permiso explícito al usuario antes de gastar créditos**) → copia intacta en `assets/models/raw/ai_3d/` → limpieza, escala, pivote y paleta en Blender → auto-rig + retargeting en Godot 4 (`SkeletonProfileHumanoid`).
   - Texturas PBR: una sola copia (`albedo`, `roughness`, `normal`) en `assets/textures/<material>/`.
3. **Inspeccionar en Blender**: revisar el asset y sus materiales con `look` (Blender MCP) desde el ángulo elevado de diorama (diagonal 3/4, perspectiva teleobjetivo ~30°).
4. **Exportar**: a `.glb` en `assets/models/` con `export_yup=True` y `export_apply=True` (CLI headless `blender -b -P tools/blender_scripts/<script>.py` para scripts reproducibles; comprobar peso > 0 bytes).
5. **Validar**: `blender -b -P tools/blender_scripts/validate_asset.py -- assets/models/<nombre>.glb tools/blender_scripts/specs/<nombre>.json` con `pass: true` y código de salida 0.
6. **Importar y comprobar en Godot**: `./tools/ci/import.sh`, test de AABB/origen del `.glb` y captura `runtime_screenshot` (Godot MCP) dentro de la escena o visor de diorama.
7. **Informe**: rutas, JSON de validación, bloque `source` y capturas (`look` / `runtime_screenshot`). Los assets principales (personajes, Pieza Maestra, piezas clave) requieren la aprobación visual del usuario.

Si las medidas o el pivote fallan, se corrige en Blender y se reexporta.
