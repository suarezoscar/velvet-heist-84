# Visión 2.0 — Velvet Heist '84

- **Estado**: aprobado por el usuario el **2026-12-20** tras entrevista `/grill-me`.
- **Documentos hermanos**: `docs/gdd/pillars.md` (pilares actualizados), `docs/gdd/art_style.md` («Terciopelo y Latón» y HUD físico asimétrico), `docs/gdd/systems/characters.md` (siluetas estilizadas).
- **Relación con la v0.1.x**: los sistemas anteriores (`docs/gdd/systems/heist.md`, `museum_v2`, cel-shading `#181`–`#194`) quedan congelados como referencia histórica dentro del repo hasta validar en vivo el **Vertical Slice** descrito al final de este documento.

## 1. Por qué una Visión 2.0
Después de varias iteraciones técnicas y parches de playtest, el proyecto acumuló dos desalineaciones claras:
1. **Estética fría y técnica**: el cel-shading con contornos, la cámara ortográfica lejana, los modelos realistas diminutos de Mixamo, los aros neón y el HUD de texto plano alejaron el juego de la fantasía de atraco elegante de 1984.
2. **Sobrepeso de reglas defensivas**: para evitar que los guardias acamparan o se aburrieran en un museo muy grande, se fueron apilando capas (20 candidatas al azar, barra de sueño y café, rejas de 30 s, sabotaje de cajas de cables en 3 pasos, huida a medias con fórmula `√G`, vúmetro técnico, minijuegos 2D). El bucle dejó de sentirse inmediato y divertido.

La **Visión 2.0** recupera una sola identidad cohesiva donde **lo que ves, lo que tocas en el HUD y lo que haces en la partida cuentan exactamente la misma historia**.

## 2. Resumen de la identidad
- **Formato**: multijugador asimétrico **1 ladrón contra 1–3 guardias** (mantiene la tensión humana contra humana, rediseñando al guardia para que cazar sea tan divertido como robar).
- **Tono**: **atraco elegante y pícaro de 1984** (*Lupin*, *Ocean's*, *Bond* de los 80). Glamour nocturno europeo, jugadas ingeniosas y momentos de «¡no puede ser que haya colado!».
- **Dirección visual**: **diorama cinematográfico «Terciopelo y Latón»** (perspectiva 3D con teleobjetivo suave FOV ~28–32°, muros seccionados en negro mate, materiales táctiles cálidos contra azul medianoche, «casa de muñecas en penumbra» en salas fuera de visión y cero aros neón).
- **HUD**: **físico y asimétrico de 1984** (papelería crema con sellos de lacre, reloj de bolsillo y maletín de terciopelo para el ladrón; portapapeles de turno, etiquetas Dymo, reloj de pulsera, campana de alarma y cinturón de cuero para el guardia).
- **Escala y ritmo**: **dioramas compactos de 8–10 salas icónicas** (sin pasillos vacíos), golpes intensos de **4–6 minutos** jugados en **serie rotando quién hace de ladrón**.

## 3. El Golpe en 3 Actos
Se sustituye la lista de 20 piezas, las rejas de 30 s, las cajas de cables y la fórmula de huida a medias por una estructura explicable en 15 segundos:

1. **Acto I — Infiltración**: el museo protege la gran pieza mediante **3 seguros repartidos en salas distintas**. El ladrón debe desactivar **2 de los 3 seguros**.
   - Como hay que elegir 2 de 3 y están separados, los guardias no pueden acampar en la Pieza Maestra.
   - Cada seguro que cae deja una señal dramática (pista/aviso) que hace escalar la tensión y reorganiza a los guardias.
2. **Acto II — El Golpe**: con 2 seguros caídos, la vitrina principal se vuelve vulnerable. El ladrón entra a por la **Pieza Maestra** icónica y deja su **tarjeta de visita**.
3. **Acto III — La Fuga**: con la Pieza Maestra en mano, el ladrón escapa por una salida exterior antes de que los guardias cierren el cerco o se agote el reloj.

Resultado claro y directo: **escapas con la pieza (gana el ladrón)** o **te capturan / se acaba el tiempo (ganan los guardias)**. Cero fórmulas intermedias.

## 4. Roles y contrajuego

### Guardia — «El constructor de la ratonera»
Fuera el sueño y el café. Cada guardia juega activamente preparando el terreno, leyendo rastros y coordinando emboscadas:
- **Polvo de talco**: espolvorea un paso clave; si el ladrón lo cruza deja huellas blancas visibles que guían la persecución.
- **Hilo con campanilla**: se tiende en puertas o umbrales; al cruzarlo sin cuidado suena una campanilla física que delata la sala.
- **Echar cerrojos**: cierra con llave una puerta estratégica para encauzar o retrasar la fuga.
- **Linterna Maglite + walkie-talkie**: barre las salas con haz cálido (delata guantes y silueta) y canta posiciones al equipo asumiendo el ruido del walkie.
- **Mesa de monitores CCTV en la garita**: se conserva como opción táctica para quien quiera ejercer de «operador» observando pantallas CRT de 1984 y guiando por walkie a sus compañeros.

### Ladrón — «El Caballero Truquista»
Ingenioso, no violento y teatral:
- **Despertador de cuerda / moneda (señuelo sonoro)**: planta un temporizador o lanza una moneda para vaciar una sala y atraer linternas lejos del objetivo.
- **Humo teatral / apagón**: recurso limitado para romper una persecución con estilo, especialmente decisivo en el Acto III.
- **Escondites de cine**: cortinas pesadas de terciopelo, armarios o muebles altos donde ocultarse mientras el haz de una linterna pasa por delante.
- **Contrajuego ante cada trampa**: rodear el talco o despistar sobre él, sortear/desarmar el hilo con campanilla, forzar el cerrojo (con coste de tiempo y ruido) y cortar la luz o tirar humo frente a la cámara CCTV.

## 5. Interacción diegética con pulso de tensión
- Abrir un seguro, forzar un cerrojo o liberar la Pieza Maestra ocurre **directamente sobre el objeto dentro del diorama**, sin paneles 2D que tapen la pantalla.
- Se mantiene pulsado **3–5 s** mientras un **aro/dial discreto de latón** muestra el progreso y permite vigilar en vivo la sala y sus puertas.
- Incluye **1–2 pulsos de precisión opcionales**: acertar acelera el trabajo y lo mantiene silencioso; fallar produce un **chasquido audible** que delata tu posición.
- **Cancelación instantánea**: soltar en cualquier momento permite correr o esconderse tras una cortina si aparece un guardia.

## 6. Sigilo base conservado
Se mantiene lo que ya funcionaba bien en la base técnica:
- **Luz y linterna**: solo los focos cálidos y las linternas delatan; las sombras y la penumbra azul protegen.
- **Superficies ruidosas**: la alfombra amortigua, mientras que el mármol y el parqué crujen y se oyen más lejos (audio posicional + ondas diegéticas muy sutiles, sin vúmetro).
- **Cámaras CCTV**: vigilables desde la mesa de monitores en la garita.

## 7. Qué se queda, qué cambia y qué sale
| Frente | Antes (v0.1.x) | Visión 2.0 |
|---|---|---|
| **Arte y cámara** | Cel-shading con contornos, neón rosa/cian, ortográfica lejana, Mixamo | Diorama «Terciopelo y Latón», perspectiva teleobjetivo, casa de muñecas en penumbra, personajes estilizados |
| **Objetivo** | 20 candidatas al azar, rejas de 30 s, cajas de cables, huida a medias (`√G`) | **Golpe en 3 Actos**: 2 de 3 seguros → 1 Pieza Maestra → Fuga |
| **Guardias** | Sueño fuera de garita, café, no correr sin alarma | Ratonera analógica (**talco**, **hilo con campanilla**, **cerrojos**) + linterna + walkie + **mesa CCTV** |
| **Ladrón** | Minijuegos 2D, monedas, somnífero | **Despertador/moneda**, **humo/apagón**, **escondites** en cortinas/muebles, interacción diegética con pulso |
| **HUD** | Texto en barras superiores oscuras, aros neón, «TÚ», vúmetro | **HUD físico y asimétrico de 1984** (tarjeta crema/lacre/reloj de bolsillo vs portapapeles/Dymo/cinturón) |
| **Escala** | `museum_v2` (~18 salas), 10–12 min | Diorama compacto de **8–10 salas icónicas**, golpes de **4–6 min** en serie rotando al ladrón |

## 8. Plan del Vertical Slice (3–4 salas)
Para validar la Visión 2.0 en vivo **sin borrar el código anterior hasta estar convencidos**, se construirá una escena aislada dentro de este mismo repositorio con 4 espacios conectados:
- **Galería Burdeos** (sala central): Pieza Maestra en vitrina de cristal y latón, foco cálido teatral, parqué en espiga y cortinas de terciopelo como escondite.
- **Galería Verde Esmeralda** (ala oeste): **Seguro 1** + arco con paso para probar polvo de talco / hilo con campanilla.
- **Despacho del Director** (ala norte/este): **Seguro 2** + puerta de fuga.
- **Garita 1984** (sala compacta conectada): mesa de madera con monitores CRT de CCTV.

### Hitos ordenados del slice
1. **Hito 1 — Maqueta «Terciopelo y Latón»**: construir la escena de 4 salas en Godot 4 con cámara perspectiva teleobjetivo (FOV ~28–32°), materiales PBR estilizados táctiles, iluminación cálida contra azul medianoche, muros con tapa negro mate y efecto «casa de muñecas en penumbra».
2. **Hito 2 — Personajes y lectura diegética**: incorporar 1 ladrón estilizado (esmoquin/gabardina y guantes blancos) y 1 guardia estilizado (uniforme clásico, gorra, placa y linterna Maglite), legibles sin aros neón ni carteles, validando movimiento, linterna y el cambio sombra/luz.
3. **Hito 3 — Bucle mínimo de 3 Actos**: implementar interacción diegética con aro de latón y pulso de tensión en los seguros y la vitrina, 1 escondite en cortina, 1 trampa de talco y/o campanilla, 1 señuelo sonoro (despertador o moneda), 1 humo teatral y fuga por la salida.
4. **Hito 4 — HUD físico asimétrico mínimo y prueba en vivo**: prototipar la tarjeta crema con lacre, reloj de bolsillo y ranuras de maletín (ladrón) y el portapapeles/Dymo, reloj analógico, campana y cinturón (guardia). Hacer una sesión de prueba local y decidir qué se migra o se poda de la v0.1.x.

## 9. Decisiones abiertas para después del Vertical Slice
- Cuántas unidades exactas lleva cada bando (p. ej. cargas de talco, hilos, despertadores y humo) — se calibrará tras jugar el Hito 3/4.
- Si los conductos o el disfraz de guardia regresan como mecánica extra o quedan fuera del primer diorama completo.
- Diseño final de la serie de golpes con rotación de papeles y puntuación de estilo (solo tras validar que una ronda individual de 4–6 min brilla).
