extends GutTest
## Tests unitarios del Hito 2 del Vertical Slice (personajes estilizados y penumbra).

const SLICE_SCENE: PackedScene = preload("res://scenes/vertical_slice/diorama_slice_v2.tscn")
const THIEF_MODEL: PackedScene = preload("res://assets/models/diorama_v2/thief_velvet.glb")
const GUARD_MODEL: PackedScene = preload("res://assets/models/diorama_v2/guard_velvet.glb")


func _measure_model_aabb(root_node: Node3D) -> AABB:
	var has_box: bool = false
	var combined: AABB = AABB()
	var stack: Array[Node] = [root_node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		for child: Node in cur.get_children():
			stack.append(child)
		if cur is MeshInstance3D:
			var mi: MeshInstance3D = cur as MeshInstance3D
			var local_box: AABB = mi.get_aabb()
			var xf: Transform3D = root_node.global_transform.affine_inverse() * mi.global_transform
			var world_box: AABB = xf * local_box
			if not has_box:
				combined = world_box
				has_box = true
			else:
				combined = combined.merge(world_box)
	return combined


func _has_emissive_material(root_node: Node3D) -> bool:
	var stack: Array[Node] = [root_node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		for child: Node in cur.get_children():
			stack.append(child)
		if cur is MeshInstance3D:
			var mi: MeshInstance3D = cur as MeshInstance3D
			if mi.mesh == null:
				continue
			for i: int in range(mi.mesh.get_surface_count()):
				var mat: Material = mi.get_active_material(i)
				if mat is StandardMaterial3D and (mat as StandardMaterial3D).emission_enabled:
					return true
	return false


func _verify_character_glb(
	scene: PackedScene, label: String, expected_anims: Array[String]
) -> void:
	var inst: Node3D = scene.instantiate() as Node3D
	add_child_autofree(inst)
	assert_not_null(inst, "%s instancia correctamente" % label)

	var aabb: AABB = _measure_model_aabb(inst)
	assert_between(
		aabb.size.y,
		1.70,
		1.85,
		"%s altura debe estar en [1.70, 1.85] m (fue %.3f)" % [label, aabb.size.y]
	)
	assert_between(
		aabb.position.y,
		-0.03,
		0.03,
		"%s pivote bottom_center (min.y=%.3f)" % [label, aabb.position.y]
	)
	assert_false(_has_emissive_material(inst), "%s no debe tener materiales emisivos" % label)

	var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
	assert_not_null(ap, "%s debe incluir AnimationPlayer" % label)
	if ap == null:
		return
	var anims: PackedStringArray = ap.get_animation_list()
	for anim_name: String in expected_anims:
		assert_true(
			anims.has(anim_name),
			"%s debe incluir animación %s (tiene %s)" % [label, anim_name, anims]
		)


func test_thief_and_guard_models_meet_vision_2_specs() -> void:
	_verify_character_glb(
		THIEF_MODEL, "thief_velvet", ["idle", "walk", "crouch_idle", "crouch_walk", "run"]
	)
	_verify_character_glb(GUARD_MODEL, "guard_velvet", ["idle", "walk_flashlight", "run"])


func test_slice_actor_switch_and_penumbra_visibility() -> void:
	var slice: DioramaSliceController = SLICE_SCENE.instantiate() as DioramaSliceController
	add_child_autofree(slice)
	await wait_physics_frames(2)

	assert_not_null(slice.thief_actor, "Debe existir ThiefActor")
	assert_not_null(slice.guard_actor, "Debe existir GuardActor")
	assert_not_null(slice.guard_actor.flashlight_spot, "GuardActor debe tener linterna Maglite")
	assert_eq(slice.get_active_actor(), slice.thief_actor, "El ladrón arranca como actor activo")

	slice.toggle_active_actor()
	assert_eq(slice.get_active_actor(), slice.guard_actor, "Tab alterna al guardia")

	slice.thief_actor.global_position = Vector3(2.7, 0.0, -2.55)
	slice.guard_actor.global_position = Vector3(-10.4, 0.0, -1.35)
	slice.set_active_room(&"RoomEmerald")
	slice.update_penumbra_visibility()
	assert_true(
		slice.thief_actor.is_hidden_by_penumbra(),
		"Sin línea de visión y en otra sala, el ladrón debe ocultarse"
	)

	slice.set_overview_enabled(true)
	assert_false(
		slice.thief_actor.is_hidden_by_penumbra(),
		"En vista general (0), ambos personajes deben verse"
	)
