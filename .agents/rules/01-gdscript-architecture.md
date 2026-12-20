---
trigger: model_decision
description: "Aplicar al escribir o revisar GDScript, escenas .tscn, señales, componentes o recursos .tres en Godot 4."
---
# Arquitectura GDScript

## Tipado y estilo
- Tipado estático siempre: variables, parámetros y retornos (`var radius: float = 5.0`, `func interact(actor: PlayerBase3D) -> void:`).
- Constantes con nombre para lo que no es balance (`const INTERACTION_DISTANCE: float = 1.8`); los números de juego van en `.tres` (ver «Datos»).
- Un archivo, una responsabilidad: objetivo de 60 a 150 líneas. CI bloquea cualquier archivo modificado que pase de **300 líneas** (`gdlint`, `max-file-lines`). Si tu cambio lo supera, extrae un componente a `src/entities/components/`. Si el archivo ya superaba el límite y el cambio no incluye su refactor, para y repórtalo.
- Cada script empieza con un docstring `##` en español (responsabilidad y dependencias). Documenta con `##` las clases, los `@export` y las funciones públicas. Comenta el porqué, no el qué.
- Logs con prefijo `[NombreClase]`. Guard clauses y `assert()` para estados nulos.

## Desacoplamiento
- Entre módulos se comunica por `SignalBus` o por `@export` (inyección), con rutas relativas cortas dentro de la propia escena. `get_parent().get_parent()` y las rutas `/root/...` quedan fuera (CI las busca con `tools/ci/check_patterns.sh`).
- Las señales nuevas se añaden en `core/signal_bus.gd` en su propio commit, siempre tipadas.
- Los sistemas del mundo (cajas fuertes, puertas, seguros, vitrinas, teléfonos) implementan `can_interact() -> bool`, `get_interaction_text() -> String` e `interact(actor: PlayerBase3D) -> void`.
- La UI solo escucha señales. Las entidades no tocan nodos de UI.

## Escenas y estructura de entidades
- La lógica va en `.gd` y `.gdshader`; las `.tscn` quedan pequeñas y modulares. A mano solo cambios triviales, y comprobar siempre que abren sin errores.
- Actores jugables e interactivos: raíz (`CharacterBody3D`, `StaticBody3D` o `Area3D`) con `CollisionShape3D` como hijo directo y tres ramas:
  - `Visuals` (`Node3D`): solo el `.glb` importado, `AnimationPlayer`, `GPUParticles3D` y Tweens.
  - `Sensors` (`Node3D`): `Area3D` (hitboxes), `RayCast3D` y `SpotLight3D` de gameplay.
  - `Components` (`Node`): solo lógica pura (`HealthComponent`, máquinas de estados). Un `Node3D` bajo un `Node` plano no hereda transformaciones, así que lo espacial va en `Visuals` o `Sensors`.
- El código heredado v0.1.x usa `VisualRoot` (los modelos de Mixamo miran a `+Z` y se giran 180° para que el frente sea `-Z`); migrarlo a `Visuals` solo cuando se decida explícitamente.

## Control de personajes y mapas (base actual)
- Cada mapa jugable v0.1.x extiende `HeistMap3D` (`src/maps/heist_map_3d.gd`), que localiza ladrón y guardias, decide el jugador local, la cámara, el HUD, la percepción y el golpe. La lógica propia del mapa va en sus ganchos (`_on_map_ready`, `_setup_online_control`…).
- Solo el personaje con `is_locally_controlled = true` lee `Input`, como mucho uno por cliente. Sin red se controla al ladrón; en builds de depuración, F1–F5 cambian de personaje.
- Para saber si hay red usa `NetManager.is_online()`. Sin red, Godot usa un `OfflineMultiplayerPeer` con autoridad sobre todo, así que `multiplayer_peer != null` e `is_multiplayer_authority()` no sirven para decidirlo.
- La IA escribe su intención con `apply_world_move()`; la simulación (gravedad, estamina, pasos) es la misma que para un humano.

## Datos
- Cada número de juego (velocidades, ruido, tiempos, distancias de detección, valores de botín) vive en un único `.tres` de `res://data/balance/` y el código lo lee de ahí, sin copia en constantes.
- Los tests comprueban relaciones entre valores (alfombra < mármol < parqué; sigilo < andar < correr) o leen el `.tres` para que los ajustes de balance no rompan la suite.
