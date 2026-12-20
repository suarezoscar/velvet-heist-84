# Personajes: vestuario, silueta y presupuesto

- **Estado**: actualizado y aprobado por el usuario el **2026-12-20** (Visión 2.0, ver `docs/gdd/vision-2.md` y `docs/gdd/art_style.md`). Sustituye a la decisión previa del 2026-10-22 (proporciones realistas de Mixamo, guantes negros y cámara ortográfica de tamaño 14).
- **Origen**: Visión 2.0 («Terciopelo y Latón», cámara de diorama cinematográfico y lectura diegética sin aros neón).
- **Relacionado**: `docs/gdd/art_style.md` (paleta y materiales), `stealth.md` (puntos de visibilidad según altura), `.agents/rules/02-blender-assets.md` (pipeline y fichas).

## Fantasía
- **Ladrón**: un caballero ladrón de guante blanco de 1984, esbelto, elegante y sin armas. Su silueta y el contraste de sus guantes blancos se leen al instante tanto en sombra como bajo un foco.
- **Guardia**: vigilante clásico de museo europeo de 1984, de silueta robusta y reconocible por su gorra de plato, su uniforme azul marino, su placa de latón y el haz cálido de su linterna Maglite.

## Reglas
- **Decisión (Visión 2.0)**: se abandonan los modelos de proporciones realistas diminutas de Mixamo (`thief_crypto.glb`, `guard_swat.glb`) en favor de **personajes 3D estilizados de animación moderna tipo *Pixar* / *Los Increíbles*** (formas suaves ligeramente exageradas y rostros muy expresivos, materiales PBR suaves sin facetas planas tipo origami ni fotorrealismo sucio). Se leen sin aros neón ni carteles flotantes.
- **Vestuario único del ladrón**: esmoquin azul medianoche de cola corta con solapa burdeos, pantalón estrecho, fedora azul medianoche con cinta fina de latón, zapatos de suela blanda y **guantes blancos nítidos**. Los guantes cumplen una función diegética clave: en penumbra destacan con suavidad y bajo la luz o linterna se delatan con claridad.
- **Vestuario único del guardia**: uniforme clásico azul marino de 1984 con camisa azul claro, gorra de plato con visera y placa de latón, cinturón de cuero con sus herramientas (bote de talco, carrete de hilo, llave de cerrojo), walkie-talkie y linterna Maglite.
- **Prohibido en ambos** (pilares 1 y 6): luces emisivas o LED, gafas de visión nocturna o tácticas, cascos, chalecos tácticos tipo SWAT, rodilleras, pistoleras, armas de fuego y manchas que se lean como sangre.
- **Silueta y legibilidad sin HUD**: ladrón y guardia deben distinguirse inequívocamente por silueta y contraste de color en el **encuadre de diorama cinematográfico** (`FOV 30°`, rotación `(-42°, 45°, 0)`, distancia `16 m`), **sin aros neón ni etiquetas flotantes («TÚ», «2»)**.
- **Medidas**: altura de **1,70–1,85 m**. Los puntos de visibilidad de cabeza y pecho en `stealth.md` se ajustan si un modelo estilizado se aparta más de 0,1 m.
- **Animaciones** que debe traer cada modelo: reposo, paso, sigilo y carrera; el ladrón, además, agachado en reposo y marcha, ocultarse/salir de un escondite (cortina o mueble) e interactuar con seguros; el guardia, además, barrer con la linterna, colocar trampa/echar cerrojo y usar walkie-talkie.

## Números
El presupuesto se fija en la ficha de cada asset (`tools/blender_scripts/specs/<nombre>.json`), como manda la regla 02.

| Mando | Dónde | Tipo | Rango aceptable | Valor y por qué |
|---|---|---|---|---|
| Triángulos por personaje | ficha del asset → presupuesto de triángulos | sensación (legibilidad y coste) | 4.000–10.000 | ≤ 10.000. Las formas limpias y estilizadas del diorama permiten siluetas muy expresivas dentro del presupuesto, con sombras suaves de varios focos y linternas. |

## Contrajuego
La legibilidad de la silueta sustituye a las ayudas artificiales:
| Acción | Quién | Qué percibe el otro bando | Cómo puede responder |
|---|---|---|---|
| Entrar en un foco o cono de linterna | ladrón | Silueta esbelta y **guantes blancos** iluminados en cálido | Escapar a la sombra, lanzar humo teatral o meterse tras una cortina/mueble. |
| Vigilar con la linterna | guardia | Haz cálido y silueta robusta con gorra y placa de latón | Bordear el cono por la espalda, distraerlo con el despertador o esperar en escondite. |

## Qué medir
| Evento o comprobación | Pregunta que responde | Señal de alarma |
|---|---|---|
| Validación del asset (regla 02) | ¿Respeta presupuesto, escala, pivote y materiales sin emisivos? | Triángulos > 10.000, altura fuera de 1,70–1,85 m, material emisivo. |
| Captura en el diorama sin HUD | ¿Se distinguen ladrón, guardia y exposición (sombra vs luz) sin aros ni texto? | Revisión del usuario: confunde roles o no lee si el ladrón está expuesto. |

## Estado
- Los modelos antiguos (`assets/models/characters/thief_crypto.glb` y `guard_swat.glb`) se mantienen solo para no romper las escenas v0.1.x existentes.
- **Bloque 2 del Vertical Slice (2026-12-20)**:
  - **Guardia (`assets/models/diorama_v2/guard_v2.glb`)**: generado con `tencent/Hunyuan3D-2.1` (0 €, PBR 2K) y adaptado en Blender (`tools/blender_scripts/adapt_characters_v2.py`) con auto-rig `mixamorig:`, ≤ 10.000 tris, `1,82 m` y animaciones humanas reales de Mixamo.
  - **Ladrón (`assets/models/diorama_v2/thief_v2.glb`)**: **provisional** generado con `trellis-community/TRELLIS` (`9.288 tris`, guantes blanqueados en Blender) hasta que se regenere en `tencent/Hunyuan3D-2.1` con la misma referencia `ladron_ref.png` para igualar la calidad facial del guardia.

## Preguntas abiertas
Ninguna.
