extends SceneTree
## Checks that everything that asks for a sound gets one of at least three takes, that many
## at once don't clip, that the volume and the mute work and are kept, and that a missing
## sound does no harm. Then that the right music plays, and that each run gets the next song.
##
##     <godot> --headless --path game --script res://tests/play_sounds.gd

const OwnFolder := preload("res://tests/own_folder.gd")
const Pointer := preload("res://tests/pointer.gd")

var app: App
var _folder := OwnFolder.make("sounds")
var _pointer := Pointer.new(root)
var _wrong: Array[String] = []
var _asked: Array[String] = []


func _initialize() -> void:
	await _open()
	_every_name()
	await _many_at_once()
	_pitch()
	_takes()
	await _a_missing_one()
	await _the_bench()
	await _the_montage()
	await _a_battle()
	await _music()
	await _volume()
	for each in _wrong:
		printerr(each)
	root.remove_child(app)
	app.free()
	OwnFolder.clear(_folder)
	quit(1 if not _wrong.is_empty() else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_wrong.append(what)


func _open() -> void:
	if app != null:
		root.remove_child(app)
		app.free()
	app = load("res://app/app.tscn").instantiate()
	app.saves.folder = _folder
	root.add_child(app)
	app.sound.asked.connect(_asked.append)
	await process_frame
	app.play(1)
	await process_frame


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout


## Whether a sound was asked for since the last time this was called.
func _heard(name: String, when: String) -> void:
	_check(_asked.has(name), "%s should be heard %s. Only these were: %s." % [name, when, _asked])
	_asked.clear()


# ---- The files ----

func _scripts(folder: String) -> Array[String]:
	var found: Array[String] = []
	for file in DirAccess.get_files_at(folder):
		if file.ends_with(".gd"):
			found.append(folder.path_join(file))
	for sub in DirAccess.get_directories_at(folder):
		found.append_array(_scripts(folder.path_join(sub)))
	return found


## Every name in the scripts has a file, and every file is used by a script.
func _every_name() -> void:
	var words := ""
	for path in _scripts("res://app") + _scripts("res://ui"):
		words += FileAccess.get_file_as_string(path)
	var wanted := {}
	var asks := RegEx.create_from_string("SoundBox\\.cue\\(([^{\\n]*)")
	var quoted := RegEx.create_from_string("\"([a-z_0-9]+)\"")
	for ask in asks.search_all(words):
		# Whatever comes after an `if` or an `==` is a question, and not a sound.
		for part in ask.get_string(1).split(" else "):
			var name := quoted.search(part.get_slice(" if ", 0))
			if name != null:
				wanted[name.get_string(1)] = true
	var tables: Array = [Noises.BY_HAND.values(), Noises.HITS.values(), Noises.LAID.values(), Noises.TRICKS.values(), Noises.DRIVES.values(), Noises.EVENTS.values(), Noises.STEPS, Montage.NOISES, SoundBox.LEVELS.keys(), SoundBox.VARIES_BY.keys(), SoundBox.GAPS.keys()]
	tables.append_array(Noises.SHOTS.values().map(func(each: Dictionary) -> Array: return each.values()))
	for table: Array in tables:
		for name: String in table:
			wanted[name] = true
	for change in ["fit", "drop", "strip", "swap", "name"]:
		wanted[TinkerBench.sound_of({"do": change, "piece": "drum"})] = true
	_check(wanted.size() > 70, "only %d sounds were found in the scripts." % wanted.size())
	for name: String in wanted:
		_check(name == "" or app.sound.takes(name).size() >= 3, "%s has %d takes, and it needs 3." % [name, app.sound.takes(name).size()])
	for file in ResourceLoader.list_directory(SoundBox.FOLDER):
		var name := file.get_basename().rstrip("_0123456789")
		_check(words.contains("\"%s\"" % name), "nothing ever plays %s." % file)
	for piece: String in Kit.order:
		var trick: String = Kit.one(piece).does
		_check(trick == "" or Noises.TRICKS.has(trick), "using %s has no sound." % piece)


# ---- Playing them ----

## The loudest that comes out over a while, from 0 to 1. The while begins when there's something to
## hear, because on a busy computer that can take a moment.
func _loudest(seconds: float) -> float:
	var ear := AudioServer.get_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1) as AudioEffectCapture
	ear.clear_buffer()
	var top := 0.0
	var until := Time.get_ticks_msec() + 3000
	while top < 0.01 and Time.get_ticks_msec() < until:
		await process_frame
		top = _heard_since(ear)
	await _wait(seconds)
	return maxf(top, _heard_since(ear))


func _heard_since(ear: AudioEffectCapture) -> float:
	var top := 0.0
	for frame in ear.get_buffer(ear.get_frames_available()):
		top = maxf(top, maxf(absf(frame.x), absf(frame.y)))
	return top


func _many_at_once() -> void:
	var ear := AudioEffectCapture.new()
	ear.buffer_length = 1.0
	AudioServer.add_bus_effect(0, ear)
	app.sound.volume = 1.0
	app.music.volume = 0.0      # Only the effects are being measured.
	SoundBox.cue("shot_gun")
	var one := await _loudest(0.3)
	_check(one > 0.05, "one shot can hardly be heard: %.3f." % one)
	var loud := 0
	for name: String in ["blast", "destroyed", "wrecked", "shot_cannon", "shot_scatter", "shot_rail", "shot_rocket", "roar", "plate", "hammer", "engine_start", "hit_metal", "hit_bump", "splash", "jets", "door", "strip", "fit_heavy", "mech_lost", "alarm"]:
		SoundBox.cue(name, {"loud": 2.0})
		loud += 1
	var many := await _loudest(0.6)
	_check(loud == SoundBox.VOICES, "that wasn't as many as can be heard at once.")
	_check(many > 0.3 and many < 0.95, "%d at once come to %.3f." % [loud, many])
	SoundBox.cue("click")
	_check(app.sound._players.size() == SoundBox.VOICES, "another needed a new player.")
	AudioServer.remove_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1)
	app.music.volume = 0.5


func _pitch() -> void:
	var heard := {}
	for i in 12:
		app.sound._last.clear()
		SoundBox.cue("hit_metal")
		var newest := app.sound._players[app.sound._started.find(app.sound._started.max())]
		for player in app.sound._players:
			if player.playing and app.sound.takes("hit_metal").has(player.stream):
				heard[player.pitch_scale] = true
		_check(newest != null and newest.pitch_scale > 0.85 and newest.pitch_scale < 1.15, "a hit was at %.2f of its pitch." % newest.pitch_scale)
	_check(heard.size() > 6, "12 hits had only %d pitches." % heard.size())


## Which take comes is a matter of luck, but never the one that was just heard.
func _takes() -> void:
	var all := app.sound.takes("hit_metal")
	var order: Array = range(60).map(func(_i: int) -> int: return all.find(app.sound._next_take("hit_metal")))
	var steps := {}
	for i in range(1, order.size()):
		steps[posmod(order[i] - order[i - 1], all.size())] = true
	_check(not steps.has(0), "the same take came twice running.")
	_check(steps.size() > 1, "the takes only go round in order.")
	_check(range(all.size()).all(func(i: int) -> bool: return order.has(i)), "not every take of a hit was used.")


func _a_missing_one() -> void:
	SoundBox.cue("nobody_made_this")
	SoundBox.cue("")
	SoundBox.cue("nobody_made_this", {"loud": 0.0, "pitch": 2.0, "long": 0.1})
	var kept := SoundBox.instance
	SoundBox.instance = null
	SoundBox.cue("click")
	SoundBox.instance = kept
	_check(app.sound.takes("nobody_made_this").is_empty(), "there's something to play for a missing sound.")
	await process_frame


# ---- What asks for them ----

func _press(words: String) -> void:
	# What was just made has no place on the screen yet.
	await process_frame
	await process_frame
	var button := Pointer.button(app, words)
	if button == null:
		_check(false, "there's no \"%s\" to press." % words)
		return
	_pointer.press(button)
	await process_frame
	await process_frame


func _the_bench() -> void:
	Motion.speed = 0.0
	app.game.stock_up()
	(app.screen as GarageScreen).refresh()
	var tinker := (app.screen as GarageScreen).tinker
	tinker.pick("left")
	_asked.clear()
	tinker.alter({"do": "fit", "part": "left", "piece": "autocannon"})
	_heard("fit_heavy", "when a weapon is started")
	tinker.alter({"do": "fit", "part": "left", "piece": "drum"})
	_heard("fit_small", "when a feed goes on")
	tinker.alter({"do": "drop", "part": "left", "place": "feed"})
	_heard("take_off", "when a feed comes off")
	tinker.alter({"do": "name", "part": "left", "name": "Bath Time"})
	_heard("paint", "when a name is painted on")
	await _press("Swap")
	_check(not _asked.has("click"), "a button clicked as well as doing something that can be heard.")
	_heard("swap", "when the weapons are swapped")
	await _press("Strip")
	_heard("strip", "when a weapon is stripped")
	tinker.fit("nothing_like_this")
	_heard("refused", "when something doesn't fit")
	await _press("Paint")
	_heard("tab", "when a tab is pressed")
	await _press("Test drive")
	_heard("click", "when a button is pressed")
	await _press("Not now")


func _the_montage() -> void:
	Motion.speed = 8.0
	_asked.clear()
	var done := [false]
	(app.screen as GarageScreen).build_then(func() -> void: done[0] = true)
	var until := Time.get_ticks_msec() + 5000
	while not done[0] and Time.get_ticks_msec() < until:
		await process_frame
	_check(done[0], "the montage never finished.")
	for name: String in ["door", "plate", "fit_heavy", "engine_start"] + Montage.NOISES:
		_check(_asked.has(name), "%s should be heard in the montage." % name)
	_check(_asked.count("engine_start") == 1, "the engine started %d times." % _asked.count("engine_start"))
	_asked.clear()


## One of everything that can happen on the way across a map, done by a careful player.
func _a_battle() -> void:
	Motion.speed = 40.0
	app.picked = {"mission": "cross", "chassis": "strider", "body": "hauler", "left": "autocannon", "right": "lion_cannon", "seed": 3}
	app.fight(true)
	var screen := app.screen as BattleScreen
	_asked.clear()
	screen.aim(0)
	_heard("aim", "when a weapon is aimed")
	screen.stop_aiming()
	for i in screen.view.arms.size():
		if screen.view.arms[i].fitted == "":
			screen.aim(i)
			_heard("refused", "when there's nothing to aim")
	screen.point_at(screen._places.keys()[-1])
	await screen.press()
	_heard("step_legs", "when a mech walks")
	screen.undo()
	_heard("undo", "when a move is taken back")
	await screen._play([{"type": "fired", "unit": 0, "side": 1, "shape": "lob", "kind": "ballistic", "round": 0, "from": screen._mech().cell, "way": -1, "spot": screen._mech().cell, "cells": [screen._mech().cell]}])
	_heard("shot_cannon", "when a cannon is fired")
	await screen._play([{"type": "burst", "cell": screen._mech().cell, "cells": [screen._mech().cell]}])
	_heard("blast", "when something blows up")
	screen.view.alarm = screen.view.turn
	screen._alarmed = false
	for i in 40:
		if screen.view.ended != "" or screen._alarmed:
			break
		await screen.end_turn()
		await _wait(0.26)      # The button won't take another press sooner.
	_check(_asked.has("end_turn"), "ending a turn should be heard.")
	_check(screen.view.ended != "" or _asked.has("alarm"), "the alarm never went.")
	_check(screen.view.ended == "" or _asked.has("mech_lost"), "losing the mech should be heard.")
	_asked.clear()


# ---- The music ----

func _has_music(name: String, where: String) -> void:
	_check(app.music.playing == name, "%s should have %s, and had %s." % [where, name, app.music.playing])


func _music() -> void:
	Motion.speed = 0.0
	for name: String in [MusicBox.THEME] + MusicBox.SONGS:
		var stream := load(MusicBox.FOLDER + name + ".ogg") as AudioStreamOggVorbis
		_check(stream != null and MusicBox.LOOPS[name] < stream.get_length(), "%s has no file, or goes back to past its end." % name)
	await _open()
	_has_music(MusicBox.THEME, "the garage")
	app.go(MenuScreen.new())
	_has_music(MusicBox.THEME, "the front door")
	app.test_drive("cross")
	_has_music(MusicBox.THEME, "a test drive")
	app.go(GarageScreen.new())
	# Four runs, so that it comes round again.
	var before: int = app.game.garage().runs
	for i in 4:
		var song := MusicBox.song(before + i)
		_check(app.game.set_out(app.game.garage().here, 5 + i), "run %d didn't start." % (i + 1))
		app.follow()
		_has_music(song, "run %d" % (i + 1))
		app.go(GarageScreen.new())
		_has_music(MusicBox.THEME, "the garage, with a run waiting,")
		app.follow()
		_has_music(song, "run %d, gone back to," % (i + 1))
		app.game.give_up()
		app.follow()
		_check(app.screen is ResultScreen, "run %d didn't end." % (i + 1))
		_has_music(song, "the end of run %d" % (i + 1))
		app.go(GarageScreen.new())
		await process_frame
	_check(range(4).map(MusicBox.song) == ["run_1", "run_2", "run_3", "run_1"], "the songs don't take turns.")
	# That it can be heard, and that its own volume turns it off.
	var ear := AudioEffectCapture.new()
	ear.buffer_length = 1.0
	AudioServer.add_bus_effect(0, ear)
	for player in app.sound._players:
		player.stop()
	await _wait(2.5)
	var heard := await _loudest(0.6)
	_check(heard > 0.02, "the music can hardly be heard: %.3f." % heard)
	app.music.volume = 0.0
	await _wait(0.3)
	ear.clear_buffer()
	await _wait(0.5)
	var quiet := _heard_since(ear)
	_check(quiet < 0.001, "the music went on at no volume: %.3f." % quiet)
	app.music.volume = 0.5
	AudioServer.remove_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1)


# ---- The volume ----

func _volume() -> void:
	Motion.speed = 0.0
	app.go(GarageScreen.new())
	await process_frame
	await process_frame
	_pointer.type(KEY_M)
	_check(app.sound.muted and AudioServer.is_bus_mute(0), "M didn't turn the sound off.")
	_pointer.type(KEY_M)
	_check(not app.sound.muted and not AudioServer.is_bus_mute(0), "M didn't turn it back on.")
	await _press("Settings")
	var row := app.find_children("*", "VolumeRow", true, false)
	_check(row.size() == 1, "Settings didn't open the volume.")
	if row.size() != 1:
		return
	(row[0] as VolumeRow).slider.value = 0.35
	_check(is_equal_approx(app.sound.volume, 0.35) and absf(AudioServer.get_bus_volume_linear(0) - 0.35) < 0.01, "the slider set the volume to %.2f." % app.sound.volume)
	(row[0] as VolumeRow).mute.button_pressed = true
	_check(app.sound.muted, "the box didn't mute it.")
	(app.find_children("*", "SettingsRows", true, false)[0] as SettingsRows).music.value = 0.2
	_check(is_equal_approx(app.music.volume, 0.2), "the music slider set it to %.2f." % app.music.volume)
	await _press("Low")
	_check(app.picture.step == Picture.FIXED.low, "Low didn't change the picture.")
	await _press("Done")
	await _open()
	_check(app.picture.choice == "low" and app.picture.step == Picture.FIXED.low, "the picture came back as %s." % app.picture.choice)
	_check(is_equal_approx(app.sound.volume, 0.35) and app.sound.muted, "it came back at %.2f, %s." % [app.sound.volume, "muted" if app.sound.muted else "not muted"])
	_check(is_equal_approx(app.music.volume, 0.2), "the music came back at %.2f." % app.music.volume)
	# Whatever the file holds, the game must open.
	var path := app.saves._settings_path()
	_check(OwnFolder.is_own(path), "a test's settings are in %s." % path)
	FileAccess.open(path, FileAccess.WRITE).store_string("[sound]\n\nvolume=\"loud\"\nmuted=[1, 2]\nmusic=\"very\"\n")
	await _open()
	_check(is_equal_approx(app.sound.volume, 0.8) and not app.sound.muted and is_equal_approx(app.music.volume, 0.5), "odd settings weren't put right.")
