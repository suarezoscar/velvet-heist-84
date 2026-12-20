# Relevo: Visión 2.0 («Terciopelo y Latón», 3 Actos y puesta a punto de herramientas)

- **Rama**: `docs/vision-2` · **PR**: pendiente · **Tarjeta**: En curso (Visión 2.0 y entorno)
- **Última herramienta**: Antigravity, 2026-12-20

## Hecho
- Archivado el trabajo previo sin confirmar de `feat/197-coberturas` en un commit WIP (`26684d1`), con pre-commit en verde y sin saltarse hooks.
- Abierta la rama nueva `docs/vision-2` desde `master` (`7253e13`).
- Actualizados `docs/gdd/pillars.md`, `docs/gdd/art_style.md`, `docs/gdd/systems/characters.md` y `docs/gdd/systems/README.md`.
- Creado `docs/gdd/vision-2.md` con el diseño completo de la Visión 2.0 y los 4 hitos del Vertical Slice de 3-4 salas.
- Actualizado el addon `mcp-for-blender` en disco (tanto en `~/.config/blender/5.3/` como en `~/.config/blender/5.2/`).
- Instalado `Phantom Camera` `v0.12.1.1` en `addons/phantom_camera/` y habilitado en `project.godot` (importado limpio con `./tools/ci/import.sh`).
- Actualizados `AGENTS.md`, `.agents/rules/02-blender-assets.md`, `.agents/rules/04-vfx-shaders-ui.md` y `.agents/rules/05-verification.md` al nuevo pipeline de Visión 2.0.

## Falta
- Pasos manuales del usuario antes de operar los editores en vivo:
  - Abrir Blender 5.3.1, reactivar `Interface: MCP for Blender` en Preferencias y pulsar `Start MCP Server` al trabajar assets.
  - Abrir Godot 4.7.2 al trabajar el Vertical Slice para conectar `godot-mcp-toolkit` (`runtime_screenshot`).
  - Quitar el servidor MCP duplicado `godot` en la configuración de Antigravity (dejando `godot-mcp-toolkit`).
  - (Opcional) Añadir el plugin **Context7** para documentación actualizada de Godot 4.7, Blender 5.x y Phantom Camera.
  - Revisar si conviene actualizar `tools/ci/blender_version.env` de `5.2.2` a `5.3.1` cuando toquemos CI.
- Arrancar el **Hito 1 del Vertical Slice** (maqueta aislada de 4 salas «Terciopelo y Latón» + `Phantom Camera` en Godot 4).

## Decisiones tomadas
Todas tomadas por el usuario el 2026-12-20 durante las entrevistas `/grill-me`:
- Tono de **atraco elegante y pícaro de 1984** (*Lupin* / *Ocean's* / *Bond* de los 80), dejando atrás el gris neo-noir seco.
- Formato **1 ladrón vs 1-3 guardias**, rediseñando al guardia para que cazar sea divertido.
- **Diorama cinematográfico «Terciopelo y Latón»**: perspectiva 3D con teleobjetivo suave (FOV ~28-32°) con `Phantom Camera`, materiales táctiles PBR estilizados, fuera cel-shading y neón synthwave, «casa de muñecas en penumbra» y cero aros neón/carteles flotantes.
- **Personajes adultos estilizados** (esmoquin/gabardina con guantes blancos para el ladrón; uniforme clásico azul marino con gorra y placa de latón para el guardia).
- **HUD físico y asimétrico de 1984**: tarjeta de visita crema con lacre, reloj de bolsillo y maletín de terciopelo (ladrón); portapapeles, etiquetas Dymo, reloj de pulsera, campana física y cinturón de cuero (guardia), hechos con **SVG nativo de Godot 4 (ThorVG)**.
- **El Golpe en 3 Actos**: 2 de 3 seguros → 1 Pieza Maestra → Fuga. Sin 20 candidatas, rejas de 30 s, cajas de cables ni fórmula `√G`.
- **Guardia «Constructor de la ratonera»**: fuera sueño y café; polvo de talco, hilo con campanilla, cerrojos, linterna, walkie y **mesa de monitores CCTV en la garita**.
- **Ladrón «Caballero Truquista»**: despertador de cuerda/moneda, humo teatral/apagón y escondites en cortinas/muebles.
- **Interacción diegética con pulso de tensión** sobre el propio objeto (sin ventanas 2D).
- **Dioramas compactos de 8-10 salas** y golpes de **4-6 minutos** en serie rotando al ladrón.
- **Pipeline de herramientas (Visión 2.0)**:
  - Flujo **agente-primero** con revisión visual del usuario (bucle obligatorio `look` + `runtime_screenshot`).
  - Base **100 % open-source/gratuita** con uso puntual y aprobado por el usuario de generación 3D IA (`generate_3d`) solo para piezas héroe (los 2 personajes estilizados y la Pieza Maestra).
  - **Kit modular `.glb` en Blender + ensamblado en escenas `.tscn` de Godot** (adiós mapas rígidos por JSON).
  - **PBR horneado en Blender + CC0 Poly Haven** (vía MCP) + **SVG nativo en Godot 4**.
  - **Audio CC0 procesado con `ffmpeg`**.
  - **RAG de documentación (Context7)**: sí recomendado. RAG local vectorial sobre el repo y Hermes Agent: descartados por ahora.
  - **Personajes**: `generate_3d` (con permiso) en pose T/A → limpieza y paleta en Blender → auto-rig + retargeting en Godot 4 (`SkeletonProfileHumanoid`).

## Preguntas pendientes al usuario
- ❓ ¿Quieres revisar o abrir PR de `docs/vision-2` contra `master` ahora, o prefieres arrancar ya con el Hito 1 del Vertical Slice (maqueta aislada de 4 salas «Terciopelo y Latón» + Phantom Camera)?
