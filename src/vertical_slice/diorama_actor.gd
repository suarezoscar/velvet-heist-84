class_name DioramaActor
extends CharacterBody3D
## Actor estilizado del Vertical Slice («Terciopelo y Latón», Hito 2).
## Controla movimiento en espacio de cámara diagonal (+45°), animaciones en ciclo,
## linterna Maglite orientada al ratón/marcha, patrulla suave cuando no está
## controlado (guardia) y ocultación por «casa de muñecas en penumbra».

const CAMERA_YAW_RAD: float = deg_to_rad(45.0)
const TURN_SPEED: float = 11.0
const PATROL_SPEED: float = 1.95
const WAYPOINT_REACH: float = 0.28
const FLASHLIGHT_AIM_PLANE: Plane = Plane(Vector3.UP, 0.0)

## Rol del personaje (&"thief" o &"guard").
@export var role: StringName = &"thief"
## Velocidad andando normal (m/s).
@export var walk_speed: float = 3.5
## Velocidad corriendo con Shift (m/s).
@export var run_speed: float = 5.6
## Velocidad agachado en sigilo con Ctrl/C (m/s).
@export var crouch_speed: float = 2.0
## Nodo raíz del modelo .glb instanciado.
@export var model_root: Node3D
## Foco cálido opcional de la linterna Maglite (guardia).
@export var flashlight_spot: SpotLight3D
## Cono visual sutil de la linterna Maglite (guardia).
@export var flashlight_beam: MeshInstance3D
## Puntos de patrulla en coordenadas globales (guardia).
@export var patrol_waypoints: PackedVector3Array = PackedVector3Array()

var _player_controlled: bool = false
var _aim_camera: Camera3D
var _flashlight_enabled: bool = true
var _hidden_by_penumbra: bool = false
var _is_crouching: bool = false
var _patrol_index: int = 0
var _anim_player: AnimationPlayer
var _current_anim: StringName = &""
var _has_mouse_aim: bool = false
var _last_mouse_pos: Vector2 = Vector2.ZERO


func _ready() -> void:
	_setup_animations()
	_apply_flashlight_visibility()
	_play_anim(&"idle")


func _physics_process(delta: float) -> void:
	if _player_controlled:
		_process_player_control(delta)
	else:
		_process_ai_behavior(delta)


## Activa o desactiva el control directo por el jugador.
func set_player_controlled(enabled: bool) -> void:
	_player_controlled = enabled
	if not enabled:
		velocity = Vector3.ZERO


## Indica si el actor está actualmente controlado por el jugador.
func is_player_controlled() -> bool:
	return _player_controlled


## Asigna la cámara usada para orientar la linterna hacia el cursor del ratón.
func set_aim_camera(cam: Camera3D) -> void:
	_aim_camera = cam


## Enciende o apaga la linterna (si este actor tiene una equipada).
func set_flashlight_enabled(enabled: bool) -> void:
	_flashlight_enabled = enabled
	_apply_flashlight_visibility()


## Indica si la linterna está encendida.
func is_flashlight_enabled() -> bool:
	return _flashlight_enabled


## Oculta o muestra el modelo y la linterna según la penumbra de sala.
func set_hidden_by_penumbra(hidden: bool) -> void:
	_hidden_by_penumbra = hidden
	if model_root != null:
		model_root.visible = not hidden
	_apply_flashlight_visibility()


## Indica si el actor está oculto actualmente por penumbra.
func is_hidden_by_penumbra() -> bool:
	return _hidden_by_penumbra


## Devuelve el nombre de la animación reproducida actualmente.
func get_current_anim() -> StringName:
	return _current_anim


## Devuelve la lista de animaciones disponibles en el modelo importado.
func get_animation_names() -> PackedStringArray:
	if _anim_player == null:
		return PackedStringArray()
	return _anim_player.get_animation_list()


## Fuerza una animación concreta (útil en capturas y pruebas unitarias).
func force_animation(anim_name: StringName, instant: bool = false) -> void:
	if _anim_player == null or not _anim_player.has_animation(anim_name):
		return
	if instant:
		_anim_player.play(anim_name, 0.0)
		_anim_player.advance(0.25)
		_current_anim = anim_name
		return
	_play_anim(anim_name)


func _setup_animations() -> void:
	if model_root == null:
		return
	_anim_player = model_root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _anim_player == null:
		return
	for anim_name: String in _anim_player.get_animation_list():
		if anim_name == "RESET":
			continue
		var anim: Animation = _anim_player.get_animation(anim_name)
		if anim != null:
			anim.loop_mode = Animation.LOOP_LINEAR


func _process_player_control(delta: float) -> void:
	var raw: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var move_dir: Vector3 = Vector3.ZERO
	if raw.length_squared() > 0.001:
		move_dir = Vector3(raw.x, 0.0, raw.y).rotated(Vector3.UP, CAMERA_YAW_RAD).normalized()

	var is_sprinting: bool = Input.is_action_pressed("sprint")
	if role == &"thief":
		_is_crouching = Input.is_action_pressed("crouch") or Input.is_action_pressed("sneak")
	else:
		_is_crouching = false

	var target_speed: float = walk_speed
	if _is_crouching:
		target_speed = crouch_speed
	elif is_sprinting:
		target_speed = run_speed

	velocity = move_dir * target_speed
	move_and_slide()

	var facing_dir: Vector3 = move_dir
	if role == &"guard":
		var mouse_dir: Vector3 = _compute_mouse_aim_dir()
		if mouse_dir.length_squared() > 0.001:
			facing_dir = mouse_dir
	if facing_dir.length_squared() > 0.001:
		_rotate_toward_dir(facing_dir, delta)

	var moving: bool = move_dir.length_squared() > 0.001
	if role == &"thief":
		if _is_crouching:
			_play_anim(&"crouch_walk" if moving else &"crouch_idle")
		elif not moving:
			_play_anim(&"idle")
		else:
			_play_anim(&"run" if is_sprinting else &"walk")
	else:
		if not moving:
			_play_anim(&"idle")
		else:
			_play_anim(&"run" if is_sprinting else &"walk_flashlight")


func _process_ai_behavior(delta: float) -> void:
	if role != &"guard" or patrol_waypoints.size() < 2:
		velocity = Vector3.ZERO
		_play_anim(&"crouch_idle" if (_is_crouching and role == &"thief") else &"idle")
		return

	var target_wp: Vector3 = patrol_waypoints[_patrol_index]
	var to_wp: Vector3 = target_wp - global_position
	to_wp.y = 0.0
	if to_wp.length() <= WAYPOINT_REACH:
		_patrol_index = (_patrol_index + 1) % patrol_waypoints.size()
		target_wp = patrol_waypoints[_patrol_index]
		to_wp = target_wp - global_position
		to_wp.y = 0.0

	if to_wp.length_squared() > 0.001:
		var dir: Vector3 = to_wp.normalized()
		velocity = dir * PATROL_SPEED
		move_and_slide()
		_rotate_toward_dir(dir, delta)
		_play_anim(&"walk_flashlight")
	else:
		velocity = Vector3.ZERO
		_play_anim(&"idle")


func _compute_mouse_aim_dir() -> Vector3:
	if _aim_camera == null:
		return Vector3.ZERO
	var viewport: Viewport = get_viewport()
	if viewport == null:
		return Vector3.ZERO
	var mouse_pos: Vector2 = viewport.get_mouse_position()
	if mouse_pos != _last_mouse_pos:
		_last_mouse_pos = mouse_pos
		_has_mouse_aim = true
	if not _has_mouse_aim:
		return Vector3.ZERO
	var ray_origin: Vector3 = _aim_camera.project_ray_origin(mouse_pos)
	var ray_dir: Vector3 = _aim_camera.project_ray_normal(mouse_pos)
	var hit: Variant = FLASHLIGHT_AIM_PLANE.intersects_ray(ray_origin, ray_dir)
	if hit == null:
		return Vector3.ZERO
	var hit_pt: Vector3 = hit as Vector3
	var aim: Vector3 = hit_pt - global_position
	aim.y = 0.0
	if aim.length_squared() < 0.04:
		return Vector3.ZERO
	return aim.normalized()


func _rotate_toward_dir(dir: Vector3, delta: float) -> void:
	# En Godot el frente del personaje es -Z.
	var target_yaw: float = atan2(-dir.x, -dir.z)
	rotation.y = lerp_angle(rotation.y, target_yaw, clampf(delta * TURN_SPEED, 0.0, 1.0))


func _apply_flashlight_visibility() -> void:
	var visible_now: bool = _flashlight_enabled and not _hidden_by_penumbra
	if flashlight_spot != null:
		flashlight_spot.visible = visible_now
	if flashlight_beam != null:
		flashlight_beam.visible = visible_now


func _play_anim(anim_name: StringName) -> void:
	if _anim_player == null or _current_anim == anim_name:
		return
	if not _anim_player.has_animation(anim_name):
		return
	_anim_player.play(anim_name, 0.16)
	_current_anim = anim_name
