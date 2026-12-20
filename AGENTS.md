# Velvet Heist '84

Sigilo táctico asimétrico multijugador (1 ladrón contra 1–3 guardias). Diorama 3D cinematográfico («Terciopelo y Latón») en Godot 4.7 (Forward+), atraco elegante y pícaro de 1984.
Norte vigente: `docs/gdd/vision-2.md`, `docs/gdd/pillars.md` y `docs/gdd/art_style.md`.

## Cómo trabajar con el usuario
- **Todo en español**: mensajes, preguntas, commits, PR, comentarios y descripciones de comandos (también todos los subagentes y tras compactar contexto).
- **Preguntas resaltadas**: cada pregunta o decisión pendiente en su propia línea como **❓ Pregunta: …**.
- **Merge con CI verde**: autorizado integrar los PR con el check «Verification Pipeline» en verde (y `reviewer` aprobado en cambios de riesgo) fijando el SHA de la cabeza; después sincronizar `master`, borrar la rama y avisar al usuario.
- **Nunca**: `--no-verify`, force push, borrar ramas remotas ajenas, tocar tokens de GitHub ni ejecutar `sudo` (lo ejecuta el usuario).
- Ante una duda de diseño o conflicto con los pilares: parar y preguntar.

## Flujo ágil (solo Antigravity)
Ciclo: **Plan → Build → Captura visual → Verify → PR**.
- Ramas `feat/<slug>`, `fix/<slug>` o `chore/<slug>` contra `master` (protegida). GitHub Issues solo como backlog opcional de ideas grandes.
- **Bucle visual obligatorio**: todo cambio visual, de cámara, iluminación, asset 3D o HUD se valida mirando capturas reales (`look` en Blender MCP o `runtime_screenshot` en Godot MCP).
- **Subagentes**: `reviewer` (contexto limpio) antes de integrar cambios con riesgo (red, seguridad, refactors grandes); `game-designer` ante cambios de reglas o mecánicas.
- **Commits**: pequeños y claros; `project.godot` y `core/signal_bus.gd` siempre en su propio commit cuando toque cambiarlos.

## Convenciones clave
- Godot 4.7.x con tipado estático; 1 unidad en Blender = 1 m en Godot (Y-up, `-Z` forward).
- Visión 2.0: cámara en perspectiva teleobjetivo suave (FOV ~28–32°) con `Phantom Camera` (`addons/phantom_camera/`); escenarios de kit modular `.glb` ensamblados en escenas `.tscn` en Godot; `.glb` inmutables en Godot (tamaño/pivote se corrigen en Blender).
- Los números de juego viven en `.tres` de `data/balance/`; comunicación entre módulos por `SignalBus` o `@export` (sin `get_parent().get_parent()` ni rutas `/root/`).

## Verificación (definición de hecho)
1. `./tools/ci/import.sh` — importación limpia sin errores.
2. `./tools/ci/check_scripts.sh <archivos>` — compila con autoloads.
3. `./tools/ci/lint.sh` — formato y lint en archivos cambiados (máx. 300 líneas).
4. `./tools/ci/check_patterns.sh` — sin patrones prohibidos.
5. `./tools/ci/run_tests.sh` — tests GUT en verde.
6. Assets validados en `pass` con `source` completo y captura visual (`look` / `runtime_screenshot`) si aplica.

## Reglas bajo demanda (`.agents/rules/`)
- `01-gdscript-architecture.md` — GDScript, entidades, control de personajes y mapas.
- `02-blender-assets.md` — Blender, Poly Haven, IA 3D (con permiso), validación `.glb`.
- `03-netcode.md` — red multijugador y autoridad del servidor.
- `04-vfx-shaders-ui.md` — shaders, VFX, lectura diegética y HUD físico SVG.
- `05-verification.md` — orden de verificación, evidencia real y capturas MCP.
- `06-textos.md` — textos para el jugador (`docs/gdd/estilo-de-textos.md`).
