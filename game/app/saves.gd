class_name Saves
extends RefCounted
## The garage and the unfinished run, as two text files. The rules make the text and read
## it back. This only keeps it safe on the disk.
##
## There are three saves. The first is in `folder`, where the only one used to be, and the
## others are in folders beside it, `<folder>_2` and `<folder>_3`. Each has another garage in it,
## in `unlocked`, with everything in it for trying things out.
##
## Each is written beside the old one first, so a crash can't leave half a file. One that
## can't be loaded is renamed to `.old-<time>`, never written over. A garage from an older
## version is copied before it's written in the new way.

const GARAGE := "garage.txt"
const RUN := "run.txt"
const SETTINGS := "settings.cfg"
const SLOTS := 3
const OTHER := "unlocked"

## Tests must set this to a folder of their own before the app starts.
var folder := "user://saves"
## Which of the saves is open, from 1.
var slot := 1
## Whether it's the other garage that's open, the one with everything in it. The real garage and
## run are never touched by it.
var everything := false
## What the player should be told, once there's a screen to say it on.
var notices: Array[String] = []

var _known := {}          ## What this copy of the game last read or wrote in each file.
var _protected := {}      ## Files that couldn't be moved aside, so mustn't be written over.


## Opens one of the saves, or starts it if there's nothing in it.
func open(game: Game, which := 1) -> void:
	slot = which
	DirAccess.make_dir_recursive_absolute(_path("").trim_suffix("/"))
	_known.clear()
	_protected.clear()
	notices.clear()
	keep("saves", {folder.get_file(): slot})
	if not OS.is_userfs_persistent():
		notices.append("Your browser isn't letting the game keep anything, so this garage will be gone when you close the page. A private window does that, and so does blocking cookies.")
	# The other garage starts with the mech from the real one.
	if everything and not FileAccess.file_exists(_path(GARAGE)) and FileAccess.file_exists(_real(GARAGE, slot)):
		DirAccess.copy_absolute(_real(GARAGE, slot), _path(GARAGE))
	var why := _load(GARAGE, game.load_garage, game)
	if why != "":
		notices.append("The garage couldn't be read. %s\n\nIts file has been set aside, not thrown away, and a new garage has been started." % why)
	why = _load(RUN, game.load_run, game)
	# After a crash between saving what a run earned and removing it, there's nothing to say.
	if why != "" and why != "This run is already over.":
		notices.append("The unfinished run couldn't be loaded. %s\n\nIts file has been set aside, not thrown away. Your garage is as you left it." % why)


## What's in a save, without opening it: {} if it's empty, and otherwise what `game.peek`
## gives, with `run` as the area an unfinished run is in, `age` in seconds, and `bad` if it
## can't be read. It's always the real garage.
func about(game: Game, which: int) -> Dictionary:
	var file := _real(GARAGE, which)
	if not FileAccess.file_exists(file):
		return {}
	var found := game.peek(FileAccess.get_file_as_string(file))
	found.bad = found.is_empty()
	found.age = maxi(int(Time.get_unix_time_from_system()) - FileAccess.get_modified_time(file), 0)
	var run := _real(RUN, which)
	found.run = game.peek_run(FileAccess.get_file_as_string(run)) if FileAccess.file_exists(run) else ""
	return found


## The save that was open last, or 0 if that one's empty.
func last() -> int:
	var which: int = clampi(setting("saves", folder.get_file(), 1), 1, SLOTS)
	return which if FileAccess.file_exists(_real(GARAGE, which)) else 0


## Empties a save. Its files are renamed, so somebody who's sorry can still get them back.
func throw_away(which: int) -> bool:
	var ok := true
	for file: String in [RUN, GARAGE, OTHER.path_join(RUN), OTHER.path_join(GARAGE)]:
		if FileAccess.file_exists(_real(file, which)):
			ok = _set_aside(_real(file, which), "thrown-away") and ok
	return ok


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


func _folder(which: int) -> String:
	return folder if which == 1 else "%s_%d" % [folder, which]


func _real(file: String, which: int) -> String:
	return _folder(which).path_join(file)


## Where one of the open save's files is.
func _path(file: String) -> String:
	return _real(OTHER.path_join(file) if everything else file, slot)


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
		if not _set_aside(_path(file), "old"):
			_protected[file] = true
	elif why == "" and file == GARAGE:
		_keep_older(game)
	_known[file] = _disk(file)
	return why


## Renames a file to `<file>.<why>-<time>`.
static func _set_aside(path: String, why: String) -> bool:
	var kept := "%s.%s-%d" % [path, why, int(Time.get_unix_time_from_system())]
	while FileAccess.file_exists(kept):
		kept += "x"
	var ok := DirAccess.rename_absolute(path, kept) == OK
	# A browser only puts files away for good after one has been written, and a new name isn't that.
	if OS.has_feature("web"):
		FileAccess.open("user://tidied", FileAccess.WRITE).store_string("1")
	return ok


## The settings are beside the saves and not among them, and every garage shares them. A
## test's are in its own folder.
func _settings_path() -> String:
	return "user://" + SETTINGS if folder.begins_with("user://") else _real(SETTINGS, 1)


func _settings() -> ConfigFile:
	var file := ConfigFile.new()
	if FileAccess.file_exists(_settings_path()):
		file.load(_settings_path())
	return file


## How the sound was left, as {volume, muted}. Whatever can't be read is as it was at first.
func sound_settings() -> Dictionary:
	var file := _settings()
	var volume: Variant = file.get_value("sound", "volume", 0.8)
	return {"volume": clampf(volume, 0.0, 1.0) if volume is float or volume is int else 0.8, "muted": file.get_value("sound", "muted", false) is bool and file.get_value("sound", "muted", false)}


func keep_sound(volume: float, muted: bool) -> void:
	keep("sound", {"volume": volume, "muted": muted})


## Any one of the settings, or `otherwise` if it was never set or makes no sense.
func setting(section: String, key: String, otherwise: Variant) -> Variant:
	var value: Variant = _settings().get_value(section, key, otherwise)
	return value if typeof(value) == typeof(otherwise) else otherwise


func keep(section: String, values: Dictionary) -> void:
	var file := _settings()
	for key: String in values:
		file.set_value(section, key, values[key])
	if file.save(_settings_path() + ".new") == OK:
		DirAccess.rename_absolute(_settings_path() + ".new", _settings_path())


## A garage from an older version of the game is about to be written in the new way, so a
## copy of how it was stays beside it.
func _keep_older(game: Game) -> void:
	var was := _disk(GARAGE).get_slice("\n", 0).strip_edges()
	if was != "" and was != game.garage_text().get_slice("\n", 0).strip_edges():
		var kept := _path(GARAGE + ".before-this-version")
		if not FileAccess.file_exists(kept):
			DirAccess.copy_absolute(_path(GARAGE), kept)
		if was.ends_with(" 2"):
			notices.append("Enemies drop their components now, so the bins no longer start full. You keep your cores, your upgrades and everything on your mech.\n\nWhat's fitted to a mech is lost with it. Everything in your bins always gets home.")
		elif was.ends_with(" 3"):
			notices.append("The van is gone. Everything in your bins now comes on every run, and always gets home. Only what's fitted to a lost mech is lost with it.\n\nYou've got back any cores you spent on a bigger van.")
		elif was.ends_with(" 4"):
			notices.append("There's a whole country out there now. Set out, and you'll see it on the map: ten areas, each with its own weather, its own machines and its own boss.\n\nThe runs you'd already won count as the Overgrown War, so the roads beyond it may be open.")
