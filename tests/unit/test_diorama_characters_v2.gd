extends GutTest
## Tests unitarios del Bloque 2 del Vertical Slice (personajes v2 y movimiento ágil).

const SLICE_SCENE: PackedScene = preload("res://scenes/vertical_slice/diorama_slice_v2.tscn")
const REQUIRED_ANIMS: Array[StringName] = [&"idle", &"walk", &"crouch_walk", &"crouch_idle", &"run"]


func _find_of_type(root: Node, target_class: String) -> Node:
	if root.get_class() == target_class:
		return root
	for child: Node in root.get_children():
		var found: Node = _find_of_type(child, target_class)
		if found != null:
			return found
	return null


func _collect_meshes(root: Node, out: Array[MeshInstance3D]) -> void:
	if root is MeshInstance3D:
		out.append(root as MeshInstance3D)
	for child: Node in root.get_children():
		_collect_meshes(child, out)


func _visual_height_m(actor: DioramaActor) -> float:
	var meshes: Array[MeshInstance3D] = []
	_collect_meshes(actor.model_pivot, meshes)
	var min_y: float = INF
	var max_y: float = -INF
	for mi: MeshInstance3D in meshes:
		if mi.name == "FlashlightCone" or mi.get_parent().name == "MagliteModel":
			continue
		var aabb: AABB = mi.get_aabb()
		if aabb.size.length_squared() < 0.0001:
			continue
		var xform: Transform3D = mi.global_transform
		for ix: int in 2:
			for iy: int in 2:
				for iz: int in 2:
					var corner: Vector3 = (
						aabb.position
						+ Vector3(
							aabb.size.x * float(ix),
							aabb.size.y * float(iy),
							aabb.size.z * float(iz)
						)
					)
					var wp: Vector3 = xform * corner
					min_y = minf(min_y, wp.y)
					max_y = maxf(max_y, wp.y)
	return max_y - min_y


func _has_emissive_material(mi: MeshInstance3D) -> bool:
	if mi.mesh == null:
		return false
	for surf: int in mi.mesh.get_surface_count():
		var mat: Material = mi.get_active_material(surf)
		if mat is BaseMaterial3D:
			var bm: BaseMaterial3D = mat as BaseMaterial3D
			if bm.emission_enabled and bm.emission_energy_multiplier > 0.0:
				return true
	return false


func test_actors_rig_animations_height_and_no_emission() -> void:
	var slice: DioramaSliceController = SLICE_SCENE.instantiate() as DioramaSliceController
	add_child_autofree(slice)

	assert_not_null(slice.thief_actor, "Debe existir ThiefActor")
	assert_not_null(slice.guard_actor, "Debe existir GuardActor")

	for actor: DioramaActor in [slice.thief_actor, slice.guard_actor]:
		var skel: Node = _find_of_type(actor.model_pivot, "Skeleton3D")
		assert_not_null(skel, "%s debe tener Skeleton3D" % actor.name)
		var ap: AnimationPlayer = actor.get_animation_player()
		assert_not_null(ap, "%s debe tener AnimationPlayer" % actor.name)
		for anim_name: StringName in REQUIRED_ANIMS:
			assert_true(
				ap.has_animation(anim_name),
				"%s debe incluir la animación '%s'" % [actor.name, anim_name]
			)
		var h: float = _visual_height_m(actor)
		assert_between(h, 1.70, 1.85, "%s fuera del rango 1,70–1,85 m (%.3f m)" % [actor.name, h])

		var meshes: Array[MeshInstance3D] = []
		_collect_meshes(actor.model_pivot, meshes)
		for mi: MeshInstance3D in meshes:
			if mi.name == "FlashlightCone":
				continue
			assert_false(
				_has_emissive_material(mi),
				"%s/%s no debe tener materiales emisivos" % [actor.name, mi.name]
			)

	assert_not_null(slice.guard_actor.flashlight_spot, "GuardActor debe tener FlashlightSpot")
	assert_true(
		slice.guard_actor.flashlight_spot.shadow_enabled,
		"La linterna del guardia debe proyectar sombras"
	)


func test_role_switch_and_dash_rules() -> void:
	var slice: DioramaSliceController = SLICE_SCENE.instantiate() as DioramaSliceController
	add_child_autofree(slice)

	assert_eq(slice.get_controlled_role(), &"thief")
	assert_true(slice.thief_actor.player_controlled)
	assert_false(slice.guard_actor.player_controlled)

	slice.set_controlled_role(&"guard")
	assert_eq(slice.get_controlled_role(), &"guard")
	assert_false(slice.thief_actor.player_controlled)
	assert_true(slice.guard_actor.player_controlled)
	assert_false(slice.guard_actor.trigger_dash(), "El guardia no debe hacer dash táctico")

	slice.set_controlled_role(&"thief")
	assert_true(slice.thief_actor.trigger_dash(), "El ladrón debe poder disparar dash táctico")
	assert_true(
		slice.thief_actor.is_dashing(), "is_dashing() debe estar activo tras trigger_dash()"
	)
	assert_false(slice.thief_actor.trigger_dash(), "El dash debe respetar el cooldown")
