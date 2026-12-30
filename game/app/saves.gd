class_name Saves
extends RefCounted
## The garage and the unfinished run, as two text files. The rules make the text and read
## it back. This only keeps it safe on the disk.
##
## Each is written beside the old one first, so a crash can't leave half a file. One that
## can't be loaded is renamed to `.old-<time>`, never written over. A garage from an older
## version is copied before it's written in the new way.

const GARAGE := "garage.txt"
const RUN := "run.txt"

## Tests must set this to a folder of their own before the app starts.
var folder := "user://saves"
## What the player should be told, once there's a screen to say it on.
var notices: Array[String] = []

var _known := {}          ## What this copy of the game last read or wrote in each file.
var _protected := {}      ## Files that couldn't be moved aside, so mustn't be written over.


func open(game: Game) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	_known.clear()
	var why := _load(GARAGE, game.load_garage, game)
	if why != "":
		notices.append("The garage couldn't be read. %s\n\nIts file has been set aside, not thrown away, and a new garage has been started." % why)
	why = _load(RUN, game.load_run, game)
	# After a crash between saving what a run earned and removing it, there's nothing to say.
	if why != "" and why != "This run is already over.":
		notices.append("The unfinished run couldn't be loaded. %s\n\nIts file has been set aside, not thrown away. Your garage is as you left it." % why)


## Gives what went wrong, or "".
func write(game: Game) -> String:
	for file: String in [GARAGE, RUN]:
		if _disk(file) != _known.get(file, "") and not _protected.has(file):
			return "Another copy of the game has saved since this one did, so this one has stopped saving."
	# A run goes only once the garage, which holds what it earned, is safely down.
	if not _put(GARAGE, game.garage_text()):
		return "The game couldn't be saved."
	var run := game.run_text()
	if run != "":
		return "" if _put(RUN, run) else "The game couldn't be saved."
	if not _protected.has(RUN) and FileAccess.file_exists(_path(RUN)):
		DirAccess.remove_absolute(_path(RUN))
	_known[RUN] = _disk(RUN)
	return ""


func _path(file: String) -> String:
	return folder.path_join(file)


func _disk(file: String) -> String:
	return FileAccess.get_file_as_string(_path(file)) if FileAccess.file_exists(_path(file)) else ""


func _put(file: String, text: String) -> bool:
	if _protected.has(file) or text == "":
		return false
	if text == _known.get(file, ""):
		return true
	var fresh := _path(file + ".new")
	var out := FileAccess.open(fresh, FileAccess.WRITE)
	var written := out != null and out.store_string(text)
	if out:
		out.flush()
		written = written and out.get_error() == OK
		out.close()
	if not written or DirAccess.rename_absolute(fresh, _path(file)) != OK:
		return false
	_known[file] = text
	return true


func _load(file: String, loader: Callable, game: Game) -> String:
	var why := ""
	if FileAccess.file_exists(_path(file)) and not loader.call(_disk(file)):
		why = game.last_problem()
		var kept := "%s.old-%d" % [_path(file), int(Time.get_unix_time_from_system())]
		while FileAccess.file_exists(kept):
			kept += "x"
		if DirAccess.rename_absolute(_path(file), kept) != OK:
			_protected[file] = true
	elif why == "" and file == GARAGE:
		_keep_older(game)
	_known[file] = _disk(file)
	return why


## A garage from an older version of the game is about to be written in the new way, so a
## copy of how it was stays beside it.
func _keep_older(game: Game) -> void:
	var was := _disk(GARAGE).get_slice("\n", 0).strip_edges()
	if was != "" and was != game.garage_text().get_slice("\n", 0).strip_edges():
		var kept := _path(GARAGE + ".before-this-version")
		if not FileAccess.file_exists(kept):
			DirAccess.copy_absolute(_path(GARAGE), kept)
		if was.ends_with(" 2"):
			notices.append("Enemies drop their components now, so the bins no longer start full. You keep your cores, your upgrades and everything on your mech, and there's a starter set in the bins.\n\nWhat's fitted to a mech is lost with it. Whatever is in the van always gets home.")
