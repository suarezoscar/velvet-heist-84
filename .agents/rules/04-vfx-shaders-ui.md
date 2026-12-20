---
trigger: model_decision
description: "Aplicar al crear shaders, VFX, decals, partículas, ondas de sonido, HUD o interfaz de usuario."
---
# VFX, shaders y UI (Visión 2.0 — «Terciopelo y Latón»)

- **Estética**: **«Terciopelo y Latón»** (1984 analógico, elegante y pícaro; `docs/gdd/art_style.md`). Nada de aspecto sci-fi, cel-shading con contornos negros, neón synthwave rosa/cian ni cajas oscuras translúcidas genéricas de UI.
- **Shaders**: viven en `assets/shaders/` y se parametrizan con uniforms; sin valores fijos dentro del código del shader.
- **Feedback diegético**: en Visión 2.0 no hay aros neón en el suelo ni carteles flotantes («TÚ», «2»). La exposición del ladrón se lee en su silueta y sus guantes blancos bajo luz cálida; las interacciones usan un aro/dial discreto de latón sobre el propio objeto; el ruido usa audio posicional y ondas muy sutiles (`SoundWave3D` con pooling, `unshaded`, disparado desde `SignalBus.noise_emitted_3d`).
- **HUD físico y asimétrico de 1984**: gráficos vectoriales **SVG nativos en Godot 4 (ThorVG)** combinados con grano sutil de papel, cuero o latón:
  - **Ladrón**: tarjeta de visita en papel crema con sellos de lacre burdeos, reloj de bolsillo de latón con aguja real y ranuras de maletín forrado en terciopelo.
  - **Guardia**: portapapeles de turno, etiquetas Dymo de plástico, reloj de pulsera analógico, campana física de alarma y cinturón de cuero con herramientas ilustradas.
- **Rendimiento**: usar pooling para ondas, huellas (`Decal`, polvo de talco) y partículas; no instanciar nodos cada frame; limitar el número de decals activos y documentar el límite en la spec.
- **Escena aislada y verificación visual**: cada VFX, iluminación, cámara o pantalla de HUD tiene escena de prueba aislada y se verifica con captura real (`runtime_screenshot` vía Godot MCP) antes de darse por cerrado.
- **Arquitectura de UI**: la UI solo escucha `SignalBus` o consulta componentes de forma reactiva; nunca modifica la lógica de juego.
