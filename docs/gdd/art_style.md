# Estilo artístico — «Terciopelo y Latón»

Estado: aprobado por el usuario el **2026-12-20** (Visión 2.0, ver `docs/gdd/vision-2.md`). Sustituye al cel-shading y al minimalismo noir de `#181`–`#194` (el código y los shaders previos permanecen intactos en el repositorio hasta validar el Vertical Slice de 3-4 salas).

## Dirección
Diorama teatral de lujo europeo de 1984: **«Terciopelo y Latón»**. Se abandonan el cel-shading con contornos negros y el neón synthwave rosa/cian. En su lugar, materiales PBR estilizados y táctiles (terciopelo mate, caoba barnizada, parqué en espiga con reflejo suave, mármol pulido, latón cepillado) bañados por focos cálidos teatrales que recortan cada sala contra la penumbra azul medianoche de las salas vecinas.

El tono es adulto, elegante y pícaro (`pillars.md`, pilar 1): ni gris técnico ni caricatura infantil. Piensa en una maqueta de museo europeo de los 80 iluminada como un escenario de cine (referencias de cámara, volumen y materiales: *Hitman GO*, *Luigi's Mansion 3*, *Gran Hotel Budapest* de noche).

## Cámara de diorama cinematográfico
- **Perspectiva 3D con teleobjetivo suave** (FOV ~28–32°), sustituyendo la cámara ortográfica lejana.
- **Ángulo diagonal 3/4 elevado** (~32–45°), conservando la lectura táctica y la orientación de movimiento.
- **Encuadre cercano**: muestra la sala activa completa y los umbrales de las salas contiguas, dando presencia real a personajes y muebles sin necesidad de iconos pegados encima.
- **Maqueta seccionada**: los muros cortados superiormente llevan una tapa limpia en negro mate (`#0d0f17`), reforzando la sensación de diorama arquitectónico.

## Paleta orientativa
| Uso | Color |
|---|---|
| Terciopelo burdeos (galería principal) | `#5a1628` |
| Verde esmeralda (galerías secundarias) | `#1d3636` |
| Caoba oscura (zócalos, mobiliario noble) | `#2a1610` |
| Parqué cálido en espiga | `#5c3422` |
| Latón cepillado (marcos, vitrinas, herrajes, diales) | `#d8ae52` |
| Papel crema (tarjetas, etiquetas, guantes del ladrón) | `#f2e8d0` |
| Sombra / penumbra azul medianoche | `#0d1226` |
| Tapa de muro seccionado | `#0d0f17` |
| Foco cálido teatral / linterna | `#ffd682` |
| Alarma carmesí | `#b82334` |

**Código de color de la luz**: **cálido = te delata** (focos de galería y linternas, cuentan para el sigilo); **frío azul medianoche = ambiente y penumbra** (no delata).

## Visibilidad («Casa de muñecas en penumbra») y lectura diegética
- **Salas fuera de tu vista**: no se tapan con una mancha negra opaca. Quedan visibles como una maqueta en penumbra azul medianoche serena, sin personajes ni acciones dinámicas dentro. Tu zona visible se ilumina cálida y viva.
- **Cero aros neón y cero carteles flotantes**: prohibidos los aros rosa/cian en el suelo y las etiquetas «TÚ», «2», etc. sobre las cabezas.
- **Exposición diegética**: si el ladrón está en sombra se funde en la penumbra azul; cuando lo toca un foco o una linterna, su silueta y sus **guantes blancos** cobran brillo cálido inmediato.
- **Ruido**: audio posicional fiel a la superficie (alfombra vs mármol/parqué) acompañado de ondas diegéticas muy sutiles en el suelo. Sin vúmetro técnico ni anillos invasivos.
- **Interacción en el mundo**: abrir seguros y la Pieza Maestra ocurre sobre el propio objeto mediante un aro/dial discreto de latón (sin ventanas 2D que tapen el diorama), con 1–2 pulsos de precisión opcionales y cancelación instantánea.

## HUD físico y asimétrico de 1984
**Prohibidas** las cajas oscuras translúcidas con bordes brillantes/neón o el aspecto de panel genérico. Todo elemento del HUD debe sentirse como un **objeto físico real de 1984** propio de su bando, reforzando la fantasía al rotar entre rondas:

- **HUD del Ladrón**:
  - **Tarjeta de visita en papel crema** con sellos de lacre burdeos (muestra el objetivo y se tacha/sella al caer cada seguro).
  - **Reloj de bolsillo de latón** con aguja real para el tiempo restante del golpe.
  - **Ranuras de maletín forrado en terciopelo** con los trucos dibujados/ilustrados (despertador de cuerda / moneda, humo teatral / apagón).
- **HUD del Guardia**:
  - **Portapapeles de turno** y **etiquetas Dymo de plástico** de 1984 con el estado del golpe y los avisos clave.
  - **Reloj de pulsera analógico** para el tiempo del turno.
  - **Campana física de alarma** que vibra cuando salta la alerta.
  - **Cinturón de cuero** con herramientas ilustradas (bote de talco, carrete de hilo con campanilla, llave de cerrojo, walkie-talkie).

## Personajes y assets
- El diseño de vestuario, silueta, proporciones y presupuesto de los personajes se define en `docs/gdd/systems/characters.md`.
- Todo asset nuevo (`.glb` o textura) mantiene su ficha en `tools/blender_scripts/specs/<nombre>.json` con origen, fecha, licencia/herramienta y validación en `pass` (regla 02): 1 unidad Blender = 1 m Godot, pivote en el suelo y frente hacia `-Z`.
- Las texturas fotográficas y los acabados de cel-shading de la v0.1.x no se reutilizan en el Vertical Slice de Visión 2.0 salvo aprobación expresa.
