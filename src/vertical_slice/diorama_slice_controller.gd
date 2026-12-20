class_name DioramaSliceController
extends Node3D
## Controlador del Vertical Slice («Terciopelo y Latón»).
## Gestiona el seguimiento con look-ahead de cámara PhantomCamera3D, el efecto
## «casa de muñecas en penumbra», el recorte de muros delanteros y la alternancia
## Tab entre Ladrón y Guardia.

const FOCUS_LERP_SPEED: float = 8.5
const LOOK_AHEAD_DIST: float = 0.85
const LIGHT_LERP_SPEED: float = 5.5
const PRIORITY_ACTIVE: int = 10
const PRIORITY_INACTIVE: int = 0

## Objetivo seguido por la cámara principal de diorama.
@export var focus_target: Node3D
## Cámara de diorama (FOV 30°, -42°, 45°, 16 m).
@export var diorama_pcam: PhantomCamera3D
## Cámara panorámica opcional (tecla 0) para revisar las 4 salas.
@export var overview_pcam: PhantomCamera3D
## Nodos raíz de las salas conectadas del Vertical Slice.
@export var room_nodes: Array[Node3D] = []
## Actor del ladrón jugable.
@export var thief_actor: DioramaActor
## Actor del guardia (patrullable o controlable con Tab).
@export var guard_actor: DioramaActor

var _active_room: StringName = &"RoomBurgundy"
var _controlled_role: StringName = &"thief"
var _overview_enabled: bool = false
var _room_bounds: Dictionary = {}
var _room_lights: Dictionary = {}
var _room_light_targets: Dictionary = {}
var _room_fx: Dictionary = {}
var _room_cut_walls: Dictionary = {}
var _room_full_walls: Dictionary = {}
var _room_centers: Dictionary = {}


func _ready() -> void:
	_cache_rooms()
	_apply_controlled_role()
	_apply_room_walls()
	_snap_room_lights()
	_update_camera_priorities()


func _process(delta: float) -> void:
	_update_focus_follow(delta)
	_update_room_from_focus()
	_interpolate_lights(delta)


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key_event: InputEventKey = event as InputEventKey
	if not key_event.pressed or key_event.echo:
		return
	match key_event.keycode:
		KEY_TAB:
			var next_role: StringName = &"guard" if _controlled_role == &"thief" else &"thief"
			set_controlled_role(next_role)
		KEY_1:
			_jump_to_room(&"RoomBurgundy")
		KEY_2:
			_jump_to_room(&"RoomEmerald")
		KEY_3:
			_jump_to_room(&"RoomOffice")
		KEY_4:
			_jump_to_room(&"RoomGuardBooth")
		KEY_0:
			set_overview_enabled(not _overview_enabled)


## Cambia el actor controlado por el jugador (&"thief" o &"guard").
func set_controlled_role(role: StringName) -> void:
	if role != &"thief" and role != &"guard":
		return
	_controlled_role = role
	_apply_controlled_role()


## Devuelve el rol actualmente controlado (&"thief" o &"guard").
func get_controlled_role() -> StringName:
	return _controlled_role


## Devuelve el nodo DioramaActor que controla actualmente el jugador.
func get_active_actor() -> DioramaActor:
	if _controlled_role == &"guard" and guard_actor != null:
		return guard_actor
	return thief_actor


## Cambia la sala activa y actualiza los muros recortables y el objetivo.
func set_active_room(room_id: StringName) -> void:
	if not _room_lights.has(room_id):
		return
	_active_room = room_id
	_apply_room_walls()


## Devuelve el identificador de la sala activa actual.
func get_active_room() -> StringName:
	return _active_room


## Activa o desactiva la cámara panorámica general de las 4 salas.
func set_overview_enabled(enabled: bool) -> void:
	_overview_enabled = enabled
	_update_camera_priorities()


## Indica si está activa la cámara panorámica general.
func is_overview_enabled() -> bool:
	return _overview_enabled


## Devuelve las energías objetivo registradas para los focos de una sala.
func get_room_light_nodes(room_id: StringName) -> Array[Light3D]:
	var result: Array[Light3D] = []
	if not _room_lights.has(room_id):
		return result
	for light: Light3D in _room_lights[room_id]:
		result.append(light)
	return result


## Fuerza un paso instantáneo de interpolación de luces (útil en tests y arranque).
func snap_lights_to_active_room() -> void:
	_snap_room_lights()


func _apply_controlled_role() -> void:
	if thief_actor != null:
		thief_actor.set_player_controlled(_controlled_role == &"thief")
	if guard_actor != null:
		guard_actor.set_player_controlled(_controlled_role == &"guard")


func _cache_rooms() -> void:
	for room: Node3D in room_nodes:
		if room == null:
			continue
		var rid: StringName = StringName(room.name)
		var lights: Array[Light3D] = []
		var targets: Dictionary = {}
		var fx_nodes: Array[Node3D] = []
		var cut_walls: Array[Node3D] = []
		var full_walls: Array[Node3D] = []
		var lights_root: Node = room.get_node_or_null("WarmLights")
		if lights_root != null:
			for child: Node in lights_root.get_children():
				if child is Light3D:
					var l: Light3D = child as Light3D
					lights.append(l)
					targets[l] = l.light_energy
				elif child is Node3D:
					fx_nodes.append(child as Node3D)
		var cut_root: Node = room.get_node_or_null("CutWalls")
		if cut_root != null:
			for child: Node in cut_root.get_children():
				if child is Node3D:
					cut_walls.append(child as Node3D)
		var full_root: Node = room.get_node_or_null("FullWalls")
		if full_root != null:
			for child: Node in full_root.get_children():
				if child is Node3D:
					full_walls.append(child as Node3D)
		_room_lights[rid] = lights
		_room_light_targets[rid] = targets
		_room_fx[rid] = fx_nodes
		_room_cut_walls[rid] = cut_walls
		_room_full_walls[rid] = full_walls
		_room_bounds[rid] = _read_room_rect(room)
		_room_centers[rid] = _rect_center_3d(_room_bounds[rid])


func _read_room_rect(room: Node3D) -> Rect2:
	var half: Vector2 = room.get_meta(&"half_size", Vector2(4.0, 3.0))
	var c: Vector3 = room.global_position
	return Rect2(c.x - half.x, c.z - half.y, half.x * 2.0, half.y * 2.0)


func _rect_center_3d(rect: Rect2) -> Vector3:
	var mid: Vector2 = rect.get_center()
	return Vector3(mid.x, 0.0, mid.y)


func _update_focus_follow(delta: float) -> void:
	if focus_target == null:
		return
	var active: DioramaActor = get_active_actor()
	if active == null:
		return
	var planar_vel: Vector3 = active.get_planar_velocity()
	var look_ahead: Vector3 = Vector3.ZERO
	if planar_vel.length_squared() > 0.04:
		look_ahead = planar_vel.normalized() * minf(planar_vel.length() * 0.25, LOOK_AHEAD_DIST)
	var desired: Vector3 = Vector3(
		clampf(active.global_position.x + look_ahead.x, -12.5, 9.5),
		0.85,
		clampf(active.global_position.z + look_ahead.z, -9.5, 3.5)
	)
	var weight: float = clampf(delta * FOCUS_LERP_SPEED, 0.0, 1.0)
	focus_target.global_position = focus_target.global_position.lerp(desired, weight)


func _update_room_from_focus() -> void:
	var ref_node: Node3D = get_active_actor()
	if ref_node == null:
		ref_node = focus_target
	if ref_node == null:
		return
	var pt: Vector2 = Vector2(ref_node.global_position.x, ref_node.global_position.z)
	for rid: StringName in _room_bounds.keys():
		var rect: Rect2 = _room_bounds[rid]
		if rect.has_point(pt):
			if rid != _active_room:
				set_active_room(rid)
			return


func _apply_room_walls() -> void:
	for rid: StringName in _room_cut_walls.keys():
		var is_active: bool = rid == _active_room
		for cut_wall: Node3D in _room_cut_walls[rid]:
			cut_wall.visible = is_active
		for full_wall: Node3D in _room_full_walls[rid]:
			full_wall.visible = not is_active


func _interpolate_lights(delta: float) -> void:
	var weight: float = clampf(delta * LIGHT_LERP_SPEED, 0.0, 1.0)
	for rid: StringName in _room_lights.keys():
		var is_lit: bool = _overview_enabled or rid == _active_room
		var targets: Dictionary = _room_light_targets[rid]
		for light: Light3D in _room_lights[rid]:
			var goal: float = float(targets[light]) if is_lit else 0.0
			light.light_energy = lerpf(light.light_energy, goal, weight)
		for fx: Node3D in _room_fx[rid]:
			fx.visible = is_lit


func _snap_room_lights() -> void:
	for rid: StringName in _room_lights.keys():
		var is_lit: bool = _overview_enabled or rid == _active_room
		var targets: Dictionary = _room_light_targets[rid]
		for light: Light3D in _room_lights[rid]:
			light.light_energy = float(targets[light]) if is_lit else 0.0
		for fx: Node3D in _room_fx[rid]:
			fx.visible = is_lit


func _jump_to_room(room_id: StringName) -> void:
	if not _room_centers.has(room_id):
		return
	set_overview_enabled(false)
	set_active_room(room_id)
	var active: DioramaActor = get_active_actor()
	if active != null:
		active.teleport_to(_room_centers[room_id])
	if focus_target != null:
		focus_target.global_position = _room_centers[room_id] + Vector3(0.0, 0.85, 0.0)


func _update_camera_priorities() -> void:
	var dio_prio: int = PRIORITY_INACTIVE if _overview_enabled else PRIORITY_ACTIVE
	var ov_prio: int = PRIORITY_ACTIVE if _overview_enabled else PRIORITY_INACTIVE
	if diorama_pcam != null and diorama_pcam.priority != dio_prio:
		diorama_pcam.priority = dio_prio
	if overview_pcam != null and overview_pcam.priority != ov_prio:
		overview_pcam.priority = ov_prio
