---
name: level-design
description: Reglas obligatorias para construir, vestir e iluminar salas del diorama «Terciopelo y Latón» sin costuras, z-fighting, artefactos de normales ni fugas de luz. Úsala siempre que se cree, edite o valide una sala, carcasa arquitectónica, mueble o iluminación de nivel.
---
# Diseño de niveles — Diorama «Terciopelo y Latón»

Aplica estas 5 reglas antes de dar por bueno cualquier cambio en salas, arquitectura o iluminación.

## 1. Arquitectura continua sin solapes
- **Prohibido solapar módulos de muro coplanares** (produce *z-fighting* visible en uniones y esquinas).
- Construye **una carcasa arquitectónica continua por sala** (`room_<sala>_shell.glb`) con huecos exactos para puertas y arcos, o tramos medidos al milímetro sin compartir caras coplanares.
- No dupliques muros compartidos entre dos salas adyacentes; remata las esquinas interiores y jambas con **pilastras de caoba y latón** para dar relieve real.
- Exporta los muros delanteros recortables en sus propios archivos continuos (`room_<sala>_front_cut.glb` y `room_<sala>_front_full.glb`).

## 2. Normales limpias (adiós efecto «almohadón»)
- En Blender (`bpy`), aplica sombreado plano (**`use_smooth = False`**) en **toda** cara arquitectónica y mueble rectangular: muros, zócalos, molduras, cornisas, pilastras, tapas negro mate, escritorios, marcos, vitrinas y carcasas CRT.
- Usa biseles discretos (`width = 0.004–0.008 m`, `segments = 1`) en bordes rectos.
- Reserva **`use_smooth = True`** únicamente para cilindros torneados, cordones curvos, cortinas con pliegues, plantas y esculturas orgánicas.

## 3. Iluminación sin fugas entre salas
- Todo foco o luz de rebote cuyo rango alcance un muro divisorio debe llevar **`shadow_enabled = true`** (`shadow_bias ~0.08`, `shadow_blur ~2.0`) o tener su `omni_range`/`spot_range` acotado estrictamente al interior de su sala.
- Las luces permanentes pequeñas (p. ej. brillo de monitores CRT en la garita) también deben quedar confinadas dentro de su sala (`shadow_enabled = true` y rango corto) para que nunca atraviesen paredes hacia salas adyacentes.
- Respeta siempre la regla «casa de muñecas en penumbra»: los focos cálidos y efectos de cada sala viven bajo su nodo `WarmLights` para atenuarse en salas inactivas.

## 4. Atrezzo de museo con presupuesto
- Viste cada sala con **4–6 piezas icónicas** manteniendo pasos libres **≥ 1,4 m** para sigilo y lectura limpia de siluetas.
- Prioriza mobiliario y decoración real CC0 de **Poly Haven** (`1k`, decimado con `COLLAPSE` si supera `4.500` triángulos, pivote `bottom_center`, colisionador simple `-colonly` y ficha `source` completa con autor y licencia en `tools/blender_scripts/specs/diorama_v2/`).
- Comprueba que ningún prop flote ni atraviese muros o zócalos.

## 5. Bucle visual de primer plano obligatorio
- Toda modificación arquitectónica, de mobiliario o de iluminación se valida mirando capturas reales en **Vulkan/Forward+ (`1280×720`)**:
  1. Vista general de diorama y vista panorámica (`0`) de las salas conectadas.
  2. **Primeros planos de auditoría** de esquinas interiores, uniones de muro, jambas de arco y muebles clave (p. ej. garita CRT) para confirmar 0 costuras, 0 *z-fighting*, 0 efecto almohadón y 0 fugas de luz.
