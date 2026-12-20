---
trigger: model_decision
description: "Aplicar al crear, adaptar, validar o exportar modelos 3D, texturas o animaciones (bpy, Blender MCP, Poly Haven, Mixamo, IA 3D) y al importar .glb en Godot."
---
# Pipeline de assets 3D (Visión 2.0 — «Terciopelo y Latón»)

## Origen de cada asset
| Tipo | Origen | Cómo |
|---|---|---|
| Kit arquitectónico modular y props «Terciopelo y Latón» | Blender (`bpy` o Blender MCP) | Piezas modulares con materiales PBR horneados o texturas CC0 de Poly Haven (`search_assets` / `import_asset`), exportadas a `.glb` y ensambladas en escenas `.tscn` en Godot |
| Personajes estilizados y piezas héroe | Generación 3D IA en pose T/A (`generate_3d` del MCP de Blender) | **Siempre pedir permiso explícito al usuario antes de gastar créditos** → limpieza, escala, pivote y paleta «Terciopelo y Latón» en Blender → auto-rig + retargeting de animaciones en Godot 4 (`SkeletonProfileHumanoid`) |
| Texturas PBR | Poly Haven (CC0) o mapas horneados en Blender | Una sola copia (`albedo`, `roughness`, `normal`) en `assets/textures/<material>/`; materiales y modelos la referencian |

La ficha de cada asset vive solo en `tools/blender_scripts/specs/<nombre>.json` (formato en `.agents/skills/asset/references/asset-card.md`) y lleva un bloque `source`:
`{ "origin": "procedural" | "polyhaven" | "mixamo" | "ai_3d" | "otro", "url": str, "license": str, "author": str }` (en `"ai_3d"`, incluir herramienta, fecha, prompt y licencia).
Un asset sin `source` completo no está hecho.

## Medidas y estructura
- 1 unidad en Blender = 1 m en Godot.
- Referencias: muro modular 2.0 × 3.0 × 0.2 m; hueco de puerta 1.2 × 2.2 m; personaje cápsula 0.8 m de diámetro × 1.8 m.
- Pivote según el campo `pivot` de la ficha: `bottom_center` (por defecto: centro X/Y de la AABB visual en el origen y mínimo Z en 0), `top_center` (objetos colgados: centro X/Y y máximo Z en 0) o `back_center` (objetos de pared: centro X y Z en el origen y la cara trasera en el plano Y=0). Aplicar escala y rotación (Ctrl+A) antes de exportar.
- Tolerancias del validador: dimensiones ±1 % (mínimo 1 mm), base ±2 mm, centro X/Y ±1 % de la dimensión (mínimo 5 mm).
- Las medidas se consiguen modelando, nunca escalando la malla de forma no uniforme después.
- Colisión estática: malla simple con sufijo `-colonly` junto a la visual (por ejemplo `SafeBox_Mesh` y `SafeBox-colonly`). Godot crea el `StaticBody3D` al importar y no la dibuja; con `-col` la malla se ve en el juego y el validador lo rechaza.
- Nombre del asset (archivo `.glb` y `name` de la ficha) en snake_case en minúsculas. Objetos y materiales: solo letras, números y guiones bajos (se admite PascalCase), más el sufijo `-col`/`-colonly` en la colisión; los espacios y puntos se transforman al exportar y rompen referencias.
- Presupuesto de triángulos: lo fija la ficha de cada asset. Props ≤ 2.000; piezas protagonistas ≤ 5.000; personajes, según `docs/gdd/systems/characters.md`. Un modelo externo que se pasa se reduce con Decimate (`COLLAPSE`).
- Los modelos externos o generados parten de una copia intacta en `assets/models/raw/<origen>/` (con `.gdignore`); el script de adaptación nunca la sobrescribe.

## Materiales y geometría
- Solo Principled BSDF con valores planos o texturas de imagen (`albedo`, `roughness`, `normal`): los nodos procedurales (Color Ramp, ruido, etc.) se pierden al exportar a glTF y deben hornearse antes.
- Los assets procedurales heredados v0.1.x usan la paleta `tools/blender_scripts/lib/palette.py` (`PALETTE`). Los nuevos assets de Visión 2.0 siguen la paleta «Terciopelo y Latón» de `docs/gdd/art_style.md`.
- Los assets externos conservan sus texturas PBR; su ficha las declara.
- Modificador BEVEL aplicado antes de exportar en piezas modulares y props, con width ≤ 0,02 m y ≤ 10 % de la menor dimensión de la pieza, y segments 1–2.

## Exportación y herramientas
- **Bucle visual obligatorio**: al crear o ajustar un asset, material o iluminación en Blender, inspeccionarlo con `look` (Blender MCP) antes de exportarlo o darlo por bueno.
- Exportar la versión final limpia a `.glb` con `export_yup=True` y `export_apply=True` (usar CLI headless `blender -b -P <script.py>` para scripts reproducibles; si el MCP da timeout al exportar, recurrir siempre al CLI).
- Mantener el MCP de Blender en localhost y sin credenciales.
- Tras exportar, comprobar que el `.glb` existe y pesa más de 0 bytes.

## Inmutabilidad y cierre
- En Godot el `.glb` se usa tal cual. Si tamaño o pivote fallan, se corrige en Blender y se reexporta.
- Un asset está hecho con su JSON de validación en `pass` (`validate_asset.py`), su bloque `source`, captura visual (`look` / `runtime_screenshot`) y un test en Godot que compruebe AABB y origen.
