class_name DioramaSliceController
extends Node3D
## Controlador del Vertical Slice («Terciopelo y Latón», Hitos 1 y 2).
## Gestiona personajes jugables (Tab alterna Ladrón/Guardia), «casa de muñecas
## en penumbra» (focos cálidos + visibilidad del rival con LoS), recorte de
## muros delanteros y el cambio de cámara con PhantomCamera3D.

const MOVE_SPEED: float = 5.5
const LIGHT_LERP_SPEED: float = 5.5
const PRIORITY_ACTIVE: int = 10
const PRIORITY_INACTIVE: int = 0
const LOS_MAX_DISTANCE: float = 14.0
const LOS_HEIGHT: float = 1.1
const WORLD_SOLID_MASK: int = 1

@export var focus_target: Node3D
@export var diorama_pcam: PhantomCamera3D
@export var overview_pcam: PhantomCamera3D
@export var main_camera: Camera3D
@export var thief_actor: DioramaActor
@export var guard_actor: DioramaActor
@export var room_nodes: Array[Node3D] = []

var _active_room: StringName = &"RoomBurgundy"
var _active_role: StringName = &"thief"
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
	_setup_actors()
	_sync_focus_to_active_actor()
	_update_room_from_focus()
	_apply_room_walls()
	_apply_room_lights(1.0)
	_update_camera_priorities()
	update_penumbra_visibility()


func _process(delta: float) -> void:
	if _has_actors():
		_sync_focus_to_active_actor()
	else:
		_handle_focus_movement(delta)
	_update_room_from_focus()
	_apply_room_lights(clampf(delta * LIGHT_LERP_SPEED, 0.0, 1.0))
	update_penumbra_visibility()


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key_event: InputEventKey = event as InputEventKey
	if not key_event.pressed or key_event.echo:
		return
	match key_event.keycode:
		KEY_TAB:
			if _has_actors():
				toggle_active_actor()
				get_viewport().set_input_as_handled()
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


## Cambia la sala activa y actualiza los muros recortables.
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
	update_penumbra_visibility()


## Indica si está activa la cámara panorámica general.
func is_overview_enabled() -> bool:
	return _overview_enabled


## Selecciona el actor controlado (&"thief" o &"guard").
func set_active_actor(role: StringName) -> void:
	if role != &"thief" and role != &"guard":
		return
	_active_role = role
	if thief_actor != null:
		thief_actor.set_player_controlled(role == &"thief")
	if guard_actor != null:
		guard_actor.set_player_controlled(role == &"guard")
	_sync_focus_to_active_actor()
	_update_room_from_focus()
	update_penumbra_visibility()


## Devuelve el actor controlado actualmente (o null si no hay actores).
func get_active_actor() -> DioramaActor:
	return thief_actor if _active_role == &"thief" else guard_actor


## Alterna el control entre el ladrón y el guardia.
func toggle_active_actor() -> void:
	set_active_actor(&"guard" if _active_role == &"thief" else &"thief")


## Aplica la regla de «casa de muñecas en penumbra» al actor no controlado.
func update_penumbra_visibility() -> void:
	var active: DioramaActor = get_active_actor()
	var other: DioramaActor = guard_actor if _active_role == &"thief" else thief_actor
	if active != null:
		active.set_hidden_by_penumbra(false)
	if other == null or active == null:
		return
	if _overview_enabled:
		other.set_hidden_by_penumbra(false)
		return
	var other_room: StringName = _find_room_for_point(other.global_position)
	var same_room: bool = other_room != &"" and other_room == _active_room
	other.set_hidden_by_penumbra(not (same_room or _has_line_of_sight(active, other)))


## Devuelve las luces cálidas registradas para una sala.
func get_room_light_nodes(room_id: StringName) -> Array[Light3D]:
	var result: Array[Light3D] = []
	if _room_lights.has(room_id):
		for light: Light3D in _room_lights[room_id]:
			result.append(light)
	return result


## Fuerza un paso instantáneo de interpolación de luces (tests y arranque).
func snap_lights_to_active_room() -> void:
	_apply_room_lights(1.0)


func _has_actors() -> bool:
	return thief_actor != null and guard_actor != null


func _setup_actors() -> void:
	if thief_actor != null:
		thief_actor.set_aim_camera(main_camera)
		thief_actor.set_player_controlled(_active_role == &"thief")
	if guard_actor != null:
		guard_actor.set_aim_camera(main_camera)
		guard_actor.set_player_controlled(_active_role == &"guard")


func _sync_focus_to_active_actor() -> void:
	var active: DioramaActor = get_active_actor()
	if focus_target != null and active != null:
		focus_target.global_position = active.global_position


func _has_line_of_sight(from_actor: DioramaActor, to_actor: DioramaActor) -> bool:
	var from_pt: Vector3 = from_actor.global_position + Vector3(0.0, LOS_HEIGHT, 0.0)
	var to_pt: Vector3 = to_actor.global_position + Vector3(0.0, LOS_HEIGHT, 0.0)
	if from_pt.distance_to(to_pt) > LOS_MAX_DISTANCE:
		return false
	var world: World3D = get_world_3d()
	if world == null:
		return false
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		from_pt, to_pt, WORLD_SOLID_MASK
	)
	query.exclude = [from_actor.get_rid(), to_actor.get_rid()]
	return world.direct_space_state.intersect_ray(query).is_empty()


func _cache_rooms() -> void:
	for room: Node3D in room_nodes:
		if room == null:
			continue
		var rid: StringName = StringName(room.name)
		var lights: Array[Light3D] = []
		var targets: Dictionary = {}
		var fx_nodes: Array[Node3D] = []
		var lights_root: Node = room.get_node_or_null("WarmLights")
		if lights_root != null:
			for child: Node in lights_root.get_children():
				if child is Light3D:
					var l: Light3D = child as Light3D
					lights.append(l)
					targets[l] = l.light_energy
				elif child is Node3D:
					fx_nodes.append(child as Node3D)
		_room_lights[rid] = lights
		_room_light_targets[rid] = targets
		_room_fx[rid] = fx_nodes
		_room_cut_walls[rid] = _collect_node3d_children(room.get_node_or_null("CutWalls"))
		_room_full_walls[rid] = _collect_node3d_children(room.get_node_or_null("FullWalls"))
		var half: Vector2 = room.get_meta(&"half_size", Vector2(4.0, 3.0))
		var c: Vector3 = room.global_position
		var rect: Rect2 = Rect2(c.x - half.x, c.z - half.y, half.x * 2.0, half.y * 2.0)
		_room_bounds[rid] = rect
		_room_centers[rid] = Vector3(rect.get_center().x, 0.0, rect.get_center().y)


func _collect_node3d_children(parent: Node) -> Array[Node3D]:
	var out: Array[Node3D] = []
	if parent == null:
		return out
	for child: Node in parent.get_children():
		if child is Node3D:
			out.append(child as Node3D)
	return out


func _find_room_for_point(pos: Vector3) -> StringName:
	var pt: Vector2 = Vector2(pos.x, pos.z)
	for rid: StringName in _room_bounds.keys():
		if (_room_bounds[rid] as Rect2).has_point(pt):
			return rid
	return &""


func _handle_focus_movement(delta: float) -> void:
	if focus_target == null:
		return
	var raw: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if raw.length_squared() < 0.001:
		return
	var dir_3d: Vector3 = Vector3(raw.x, 0.0, raw.y).rotated(Vector3.UP, deg_to_rad(45.0))
	focus_target.global_position += dir_3d.normalized() * MOVE_SPEED * delta
	focus_target.global_position.x = clampf(focus_target.global_position.x, -12.5, 9.5)
	focus_target.global_position.z = clampf(focus_target.global_position.z, -9.5, 3.5)


func _update_room_from_focus() -> void:
	if focus_target == null:
		return
	var rid: StringName = _find_room_for_point(focus_target.global_position)
	if rid != &"" and rid != _active_room:
		set_active_room(rid)


func _apply_room_walls() -> void:
	for rid: StringName in _room_cut_walls.keys():
		var is_active: bool = rid == _active_room
		for cut_wall: Node3D in _room_cut_walls[rid]:
			cut_wall.visible = is_active
		for full_wall: Node3D in _room_full_walls[rid]:
			full_wall.visible = not is_active


func _apply_room_lights(weight: float) -> void:
	for rid: StringName in _room_lights.keys():
		var is_lit: bool = _overview_enabled or rid == _active_room
		var targets: Dictionary = _room_light_targets[rid]
		for light: Light3D in _room_lights[rid]:
			var goal: float = float(targets[light]) if is_lit else 0.0
			light.light_energy = goal if weight >= 1.0 else lerpf(light.light_energy, goal, weight)
		for fx: Node3D in _room_fx[rid]:
			fx.visible = is_lit


func _jump_to_room(room_id: StringName) -> void:
	if not _room_centers.has(room_id):
		return
	set_overview_enabled(false)
	var dest: Vector3 = _room_centers[room_id]
	var active: DioramaActor = get_active_actor()
	if active != null:
		active.global_position = dest
	if focus_target != null:
		focus_target.global_position = dest
	set_active_room(room_id)
	update_penumbra_visibility()


func _update_camera_priorities() -> void:
	var dio_prio: int = PRIORITY_INACTIVE if _overview_enabled else PRIORITY_ACTIVE
	var ov_prio: int = PRIORITY_ACTIVE if _overview_enabled else PRIORITY_INACTIVE
	if diorama_pcam != null and diorama_pcam.priority != dio_prio:
		diorama_pcam.priority = dio_prio
	if overview_pcam != null and overview_pcam.priority != ov_prio:
		overview_pcam.priority = ov_prio
