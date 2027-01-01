extends SceneTree
## Prints the licence of Godot, and of everything in it, for package/licences.py.


func _initialize() -> void:
	print("LICENCES START HERE")
	print(Engine.get_license_text())
	print("\nGodot is made with these:\n")
	for part: Dictionary in Engine.get_copyright_info():
		print(part.name)
		for piece: Dictionary in part.parts:
			for who: String in piece.copyright:
				print("    (c) ", who)
			print("    Licence: ", piece.license)
	var texts := Engine.get_license_info()
	for each: String in texts:
		print("\n---- ", each, " ----\n\n", texts[each])
	quit()
