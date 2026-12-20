# Relevo: Visión 2.0 («Terciopelo y Latón», 3 Actos y plan del Vertical Slice)

- **Rama**: `docs/vision-2` · **PR**: pendiente · **Tarjeta**: En curso (documentación de Visión 2.0)
- **Última herramienta**: Antigravity, 2026-12-20

## Hecho
- Archivado el trabajo previo sin confirmar de `feat/197-coberturas` en un commit WIP (`26684d1`), con pre-commit en verde y sin saltarse hooks.
- Abierta la rama nueva `docs/vision-2` desde `master` (`7253e13`).
- Actualizados `docs/gdd/pillars.md`, `docs/gdd/art_style.md`, `docs/gdd/systems/characters.md` y `docs/gdd/systems/README.md`.
- Creado `docs/gdd/vision-2.md` con el diseño completo de la Visión 2.0 y los 4 hitos del Vertical Slice de 3-4 salas.

## Falta
- Revisión/confirmación del usuario sobre los documentos de `docs/vision-2` (y decidir si se abre PR hacia `master`).
- Arrancar el **Hito 1 del Vertical Slice** (maqueta aislada de 4 salas «Terciopelo y Latón» en Godot 4).
- Definir más adelante (tras validar el slice) cargas exactas de gadgets/trampas y qué parte del código v0.1.x se poda o migra.

## Decisiones tomadas
Todas tomadas por el usuario el 2026-12-20 durante la entrevista `/grill-me`:
- Tono de **atraco elegante y pícaro de 1984** (*Lupin* / *Ocean's* / *Bond* de los 80), dejando atrás el gris neo-noir seco.
- Formato **1 ladrón vs 1-3 guardias**, rediseñando al guardia para que cazar sea divertido.
- **Diorama cinematográfico «Terciopelo y Latón»**: perspectiva 3D con teleobjetivo suave (FOV ~28-32°), materiales táctiles PBR estilizados, fuera cel-shading y neón synthwave, «casa de muñecas en penumbra» en salas no vistas y cero aros neón/carteles flotantes.
- **Personajes adultos estilizados** (esmoquin/gabardina con guantes blancos para el ladrón; uniforme clásico azul marino con gorra y placa de latón para el guardia), sin proporciones realistas diminutas de Mixamo ni caricatura infantil.
- **HUD físico y asimétrico de 1984**: tarjeta de visita crema con lacre, reloj de bolsillo y maletín de terciopelo (ladrón); portapapeles, etiquetas Dymo, reloj de pulsera, campana física y cinturón de cuero (guardia).
- **El Golpe en 3 Actos**: 2 de 3 seguros → 1 Pieza Maestra → Fuga. Sin 20 candidatas, rejas de 30 s, cajas de cables ni fórmula `√G`.
- **Guardia «Constructor de la ratonera»**: fuera sueño y café; polvo de talco, hilo con campanilla, cerrojos, linterna, walkie y **mesa de monitores CCTV en la garita**.
- **Ladrón «Caballero Truquista»**: despertador de cuerda/moneda, humo teatral/apagón y escondites en cortinas/muebles.
- **Interacción diegética con pulso de tensión** sobre el propio objeto (sin ventanas 2D).
- **Dioramas compactos de 8-10 salas** y golpes de **4-6 minutos** en serie rotando al ladrón.
- **Aterrizaje incremental**: Vertical Slice aislado de 3-4 salas dentro de este mismo repo antes de borrar o migrar el código anterior.

## Preguntas pendientes al usuario
- ❓ ¿Quieres revisar o abrir PR de `docs/vision-2` contra `master` ahora, o prefieres arrancar ya con el Hito 1 del Vertical Slice (maqueta aislada de 4 salas en Godot 4)?
