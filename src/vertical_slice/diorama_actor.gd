class_name DioramaActor
extends CharacterBody3D
## Actor estilizado del Vertical Slice («Terciopelo y Latón»).
## Implementa movimiento ágil con aceleración/frenado snappy, inclinación corporal
## al girar y acelerar (lean/pitch), sincronización de animaciones Mixamo sin
## patinaje, sigilo agachado y paso táctico (dash) con Espacio para el ladrón.

const CAMERA_YAW_RAD: float = deg_to_rad(45.0)
const GRAVITY: float = 24.0
const ANIM_BLEND_SEC: float = 0.16

## Rol del personaje (&"thief" o &"guard").
@export var actor_role: StringName = &"thief"
## Velocidad de paso normal en m/s.
@export var walk_speed: float = 3.4
## Velocidad agachado en sigilo en m/s.
@export var stealth_speed: float = 2.0
## Velocidad del impulso táctico corto (Espacio) en m/s.
@export var dash_speed: float = 8.4
## Duración del impulso táctico en segundos.
@export var dash_duration: float = 0.22
## Tiempo de recarga del impulso táctico en segundos.
@export var dash_cooldown: float = 1.05
## Aceleración de respuesta al iniciar o cambiar dirección.
@export var accel: float = 28.0
## Desaceleración al soltar controles.
@export var decel: float = 34.0
## Velocidad de giro hacia la dirección de movimiento.
@export var turn_speed: float = 14.0
## Indica si el actor está siendo controlado por el jugador.
@export var player_controlled: bool = false
## Puntos de patrulla en coordenadas globales (solo guardia sin control manual).
@export var patrol_points: PackedVector3Array = PackedVector3Array()
## Pausa en segundos al alcanzar cada punto de patrulla.
@export var patrol_wait_time: float = 1.6
## Pivot visual que contiene el .glb riggeado y recibe la inclinación corporal.
@export var model_pivot: Node3D
## Foco cálido opcional de la linterna Maglite del guardia.
@export var flashlight_spot: SpotLight3D
## Cono volumétrico sutil opcional asociado a la linterna.
@export var flashlight_cone: MeshInstance3D

var _anim_player: AnimationPlayer
var _current_anim: StringName = &""
var _dash_timer: float = 0.0
var _dash_cd_timer: float = 0.0
var _dash_dir: Vector3 = Vector3.FORWARD
var _crouching: bool = false
var _patrol_index: int = 0
var _patrol_wait_timer: float = 0.0
var _sweep_time: float = 0.0
var _prev_yaw: float = 0.0
var _lean_z: float = 0.0
var _pitch_x: float = 0.0
var _base_facing_yaw: float = 0.0


func _ready() -> void:
	_base_facing_yaw = rotation.y
	_prev_yaw = rotation.y
	_anim_player = _find_animation_player(model_pivot if model_pivot != null else self)
	_configure_animation_loops()
	_play_anim(&"idle", 1.0)


func _physics_process(delta: float) -> void:
	_dash_cd_timer = maxf(0.0, _dash_cd_timer - delta)
	var move_dir: Vector3 = Vector3.ZERO
	var target_speed: float = walk_speed

	if _dash_timer > 0.0:
		_dash_timer = maxf(0.0, _dash_timer - delta)
		move_dir = _dash_dir
		target_speed = dash_speed
	elif player_controlled:
		_crouching = _is_crouch_pressed() if actor_role == &"thief" else false
		var raw: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
		if raw.length_squared() > 0.001:
			move_dir = Vector3(raw.x, 0.0, raw.y).rotated(Vector3.UP, CAMERA_YAW_RAD).normalized()
		target_speed = stealth_speed if _crouching else walk_speed
	else:
		_crouching = false
		move_dir = _compute_patrol_direction(delta)
		target_speed = walk_speed * 0.72

	_apply_motion(move_dir, target_speed, delta)
	_apply_body_tilt(move_dir, delta)
	_update_animation()


func _unhandled_input(event: InputEvent) -> void:
	if not player_controlled or actor_role != &"thief":
		return
	if event is InputEventKey:
		var key_ev: InputEventKey = event as InputEventKey
		if key_ev.pressed and not key_ev.echo and key_ev.keycode == KEY_SPACE:
			trigger_dash()


## Activa o desactiva el control manual de este actor.
func set_player_controlled(enabled: bool) -> void:
	player_controlled = enabled
	if not enabled:
		_crouching = false


## Dispara el impulso táctico corto (solo disponible para el ladrón).
func trigger_dash() -> bool:
	if actor_role != &"thief" or _dash_cd_timer > 0.0 or _dash_timer > 0.0:
		return false
	var input_vec: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if input_vec.length_squared() > 0.01:
		_dash_dir = (
			Vector3(input_vec.x, 0.0, input_vec.y).rotated(Vector3.UP, CAMERA_YAW_RAD).normalized()
		)
	else:
		_dash_dir = -global_transform.basis.z.normalized()
	_dash_dir.y = 0.0
	if _dash_dir.length_squared() < 0.001:
		_dash_dir = Vector3.FORWARD
	_dash_dir = _dash_dir.normalized()
	_dash_timer = dash_duration
	_dash_cd_timer = dash_cooldown
	_crouching = false
	return true


## Indica si el actor está en medio de un impulso táctico.
func is_dashing() -> bool:
	return _dash_timer > 0.0


## Indica si el actor está agachado en sigilo.
func is_crouching() -> bool:
	return _crouching


## Devuelve el nombre de la animación actual.
func get_current_anim() -> StringName:
	return _current_anim


## Devuelve la velocidad horizontal en el plano XZ.
func get_planar_velocity() -> Vector3:
	return Vector3(velocity.x, 0.0, velocity.z)


## Devuelve el AnimationPlayer detectado dentro del modelo riggeado.
func get_animation_player() -> AnimationPlayer:
	return _anim_player


## Teletransporta limpiamente al actor cancelando velocidad residual.
func teleport_to(world_pos: Vector3) -> void:
	global_position = world_pos
	velocity = Vector3.ZERO
	_dash_timer = 0.0


func _apply_motion(move_dir: Vector3, target_speed: float, delta: float) -> void:
	var planar: Vector3 = Vector3(velocity.x, 0.0, velocity.z)
	var desired: Vector3 = move_dir * target_speed
	var rate: float = accel if move_dir.length_squared() > 0.001 else decel
	if _dash_timer > 0.0:
		planar = desired
	else:
		planar = planar.move_toward(desired, rate * delta)

	velocity.x = planar.x
	velocity.z = planar.z
	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= GRAVITY * delta

	if move_dir.length_squared() > 0.001:
		var target_yaw: float = atan2(-move_dir.x, -move_dir.z)
		rotation.y = lerp_angle(rotation.y, target_yaw, clampf(turn_speed * delta, 0.0, 1.0))
	elif not player_controlled and actor_role == &"guard" and _patrol_wait_timer > 0.0:
		_sweep_time += delta
		rotation.y = _base_facing_yaw + sin(_sweep_time * 1.15) * 0.42

	move_and_slide()
	if global_position.y < -0.5:
		global_position.y = 0.0
		velocity.y = 0.0


func _apply_body_tilt(move_dir: Vector3, delta: float) -> void:
	if model_pivot == null:
		return
	var yaw_delta: float = wrapf(rotation.y - _prev_yaw, -PI, PI)
	_prev_yaw = rotation.y
	var angular_vel: float = yaw_delta / maxf(delta, 0.0001)
	var target_lean: float = clampf(angular_vel * 0.022, -0.16, 0.16)
	var planar_speed: float = get_planar_velocity().length()
	var target_pitch: float = 0.0
	if _dash_timer > 0.0:
		target_pitch = -0.16
	elif move_dir.length_squared() > 0.001:
		target_pitch = -clampf(planar_speed / maxf(walk_speed, 0.1) * 0.075, 0.0, 0.10)

	var weight: float = clampf(delta * 12.0, 0.0, 1.0)
	_lean_z = lerpf(_lean_z, target_lean, weight)
	_pitch_x = lerpf(_pitch_x, target_pitch, weight)
	model_pivot.rotation.z = _lean_z
	model_pivot.rotation.x = _pitch_x


func _compute_patrol_direction(delta: float) -> Vector3:
	if actor_role != &"guard" or patrol_points.is_empty():
		return Vector3.ZERO
	if _patrol_wait_timer > 0.0:
		_patrol_wait_timer = maxf(0.0, _patrol_wait_timer - delta)
		return Vector3.ZERO
	var target: Vector3 = patrol_points[_patrol_index]
	var to_target: Vector3 = target - global_position
	to_target.y = 0.0
	if to_target.length() <= 0.35:
		_patrol_index = (_patrol_index + 1) % patrol_points.size()
		_patrol_wait_timer = patrol_wait_time
		_base_facing_yaw = rotation.y
		_sweep_time = 0.0
		return Vector3.ZERO
	return to_target.normalized()


func _update_animation() -> void:
	if _anim_player == null:
		return
	var speed: float = get_planar_velocity().length()
	var desired: StringName = &"idle"
	var scale: float = 1.0
	if _dash_timer > 0.0:
		desired = &"run"
		scale = 1.45
	elif speed > 0.20:
		if _crouching:
			desired = &"crouch_walk"
			scale = clampf(speed / maxf(stealth_speed, 0.5), 0.75, 1.35)
		elif speed > walk_speed * 1.15:
			desired = &"run"
			scale = clampf(speed / maxf(walk_speed, 0.5), 1.0, 1.5)
		else:
			desired = &"walk"
			scale = clampf(speed / maxf(walk_speed * 0.85, 0.5), 0.75, 1.35)
	elif _crouching:
		desired = &"crouch_idle"
	else:
		desired = &"idle"
	_play_anim(desired, scale)


func _play_anim(anim_name: StringName, speed_scale: float) -> void:
	if _anim_player == null or not _anim_player.has_animation(anim_name):
		return
	if _current_anim != anim_name:
		_current_anim = anim_name
		_anim_player.play(anim_name, ANIM_BLEND_SEC)
	_anim_player.speed_scale = speed_scale


func _configure_animation_loops() -> void:
	if _anim_player == null:
		return
	for lib_name: StringName in _anim_player.get_animation_library_list():
		var lib: AnimationLibrary = _anim_player.get_animation_library(lib_name)
		if lib == null:
			continue
		for anim_name: StringName in lib.get_animation_list():
			var anim: Animation = lib.get_animation(anim_name)
			if anim != null:
				anim.loop_mode = Animation.LOOP_LINEAR


func _is_crouch_pressed() -> bool:
	return Input.is_key_pressed(KEY_SHIFT) or Input.is_key_pressed(KEY_C)


func _find_animation_player(root: Node) -> AnimationPlayer:
	if root == null:
		return null
	if root is AnimationPlayer:
		return root as AnimationPlayer
	for child: Node in root.get_children():
		var found: AnimationPlayer = _find_animation_player(child)
		if found != null:
			return found
	return null
