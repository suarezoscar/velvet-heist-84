extends GutTest
## Tests unitarios del Hito 1 del Vertical Slice («Terciopelo y Latón»).

const SLICE_SCENE: PackedScene = preload("res://scenes/vertical_slice/diorama_slice_v2.tscn")


func test_scene_has_four_rooms_and_diorama_fov() -> void:
	var slice: DioramaSliceController = SLICE_SCENE.instantiate() as DioramaSliceController
	add_child_autofree(slice)

	assert_not_null(slice, "La escena debe instanciar DioramaSliceController")
	for room_name: String in ["RoomBurgundy", "RoomEmerald", "RoomOffice", "RoomGuardBooth"]:
		assert_not_null(slice.find_child(room_name, true, false), "Falta la sala %s" % room_name)

	assert_not_null(slice.diorama_pcam, "Debe existir DioramaPCam")
	assert_eq(slice.diorama_pcam.camera_3d_resource.fov, 30.0, "FOV canónico de diorama = 30°")

	slice.set_active_room(&"RoomEmerald")
	slice.snap_lights_to_active_room()

	assert_eq(slice.get_active_room(), &"RoomEmerald")
	var emerald_lights: Array[Light3D] = slice.get_room_light_nodes(&"RoomEmerald")
	var burgundy_lights: Array[Light3D] = slice.get_room_light_nodes(&"RoomBurgundy")
	assert_gt(emerald_lights.size(), 0, "RoomEmerald debe tener luces cálidas")
	assert_gt(burgundy_lights.size(), 0, "RoomBurgundy debe tener luces cálidas")

	for light: Light3D in emerald_lights:
		assert_gt(
			light.light_energy, 0.0, "Las luces cálidas de la sala activa deben estar encendidas"
		)
	for light: Light3D in burgundy_lights:
		assert_almost_eq(
			light.light_energy,
			0.0,
			0.001,
			"Las luces cálidas fuera de la sala activa deben apagarse"
		)
