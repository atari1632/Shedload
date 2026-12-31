extends RefCounted
## A folder a test makes for itself, so that clearing up can never delete anything else.
##
##     const OwnFolder := preload("res://tests/own_folder.gd")
##     var folder := OwnFolder.make("shell", given)     ## <given>/shedload-shell-<process id>
##     OwnFolder.clear(folder)
##
## `given` is the player's `folder=`, or nothing for the system's temporary folder.
## `clear` refuses any path that isn't in a folder named that way.

const MARK := "shedload-"


static func make(test: String, given := "") -> String:
	var inside := given if given != "" else OS.get_temp_dir()
	var folder := inside.path_join("%s%s-%d" % [MARK, test, OS.get_process_id()])
	clear(folder)      # A process id can come round again.
	DirAccess.make_dir_recursive_absolute(folder)
	return folder


## Whether a path is one of these folders, or inside one.
static func is_own(path: String) -> bool:
	return path.is_absolute_path() and Array(path.simplify_path().split("/")).any(func(part: String) -> bool: return _named(part))


static func _named(part: String) -> bool:
	return part.begins_with(MARK) and part.get_slice("-", part.get_slice_count("-") - 1).is_valid_int()


## Deletes a folder and everything in it. Gives false, and deletes nothing, if it isn't a
## test's own.
static func clear(path: String) -> bool:
	if not is_own(path):
		return false
	if DirAccess.dir_exists_absolute(path):
		for file in DirAccess.get_files_at(path):
			DirAccess.remove_absolute(path.path_join(file))
		var here := DirAccess.open(path)
		for sub in DirAccess.get_directories_at(path):
			if here.is_link(sub):
				here.remove(sub)      # Only the link. What it leads to isn't the test's.
			else:
				clear(path.path_join(sub))
		DirAccess.remove_absolute(path)
	return true
