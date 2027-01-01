class_name SoundBox
extends Node
## Every sound in the game. The files are in `res://audio/effects`, and sound/pack.py makes
## them. `App` has the only sound box, and anything can ask it for a sound:
##
##     SoundBox.cue("hit_metal")
##     SoundBox.cue("step_legs", {"loud": 0.5, "pitch": 1.2})
##     SoundBox.cue("step_tracks", {"long": 0.8})      ## Fades away after 0.8 seconds.
##
## Nothing happens if there's no such file, or no sound box, so a sound can be asked for
## before anybody has made it. Every sound has at least three takes, in files ending in `_2`,
## `_3` and so on. One is picked at random, and never the same one twice running.
##
## Buttons make their own click, unless what they did made a sound.

## The volume or the mute is different now.
signal changed
## Something asked for a sound, whether or not there is one. For tests.
signal asked(name: String)

const FOLDER := "res://audio/effects/"
## How many can be heard at once. After that, the oldest makes way.
const VOICES := 20
## How loud each is beside the others, in decibels. The files themselves are all equally loud.
const LEVEL := -7.0
const LEVELS := {
	"click": -11.0, "tab": -11.0, "aim": -15.0, "refused": -15.0, "undo": -13.0, "end_turn": -10.0,
	"shot_cannon": -4.0, "shot_scatter": -5.0, "shot_rail": -5.0, "shot_hum": -9.0, "shot_spray": -9.0, "shot_zap": -9.0,
	"hit_acid": -11.0, "hit_energy": -10.0, "hit_blocked": -9.0,
	"piano_falls": -13.0, "piano_lands": -3.0,
	"blast": -3.0, "destroyed": -4.0, "wrecked": -5.0, "too_hot": -10.0,
	"step_legs": -13.0, "step_lads": -11.0, "step_wheels": -14.0, "step_tracks": -14.0, "step_hover": -15.0, "step_air": -14.0,
	"lay_fire": -9.0, "lay_acid": -10.0, "lay_smoke": -11.0, "lay_oil": -8.0, "lay_mine": -11.0,
	"wakes": -13.0, "arrives": -9.0, "alarm": -10.0, "roar": -4.0, "hungry": -5.0, "stolen": -8.0,
	"welder": -12.0, "spanner": -8.0, "plate": -5.0, "engine_start": -5.0,
	"mission_done": -6.0, "run_won": -6.0, "mech_lost": -5.0, "drive_home": -6.0,
}
## How far the pitch wanders, so that nothing sounds the same twice. Tunes stay in tune.
const VARIES := 0.06
const VARIES_BY := {
	"step_legs": 0.12, "step_lads": 0.12, "hit_metal": 0.1, "shot_gun": 0.08, "fit_small": 0.1, "fit_heavy": 0.1,
	"mission_done": 0.0, "run_won": 0.0, "drive_home": 0.0, "drop_rare": 0.0, "alarm": 0.0, "aim": 0.0, "undo": 0.0, "refused": 0.0,
}
## The least time between two of the same, in milliseconds. Things that often happen all
## at once need longer, or they'd only be one loud noise.
const GAP := 40
const GAPS := {
	"blast": 200, "lay_fire": 250, "lay_acid": 250, "lay_smoke": 250, "lay_oil": 250, "lay_mine": 150, "wakes": 200, "repair": 400, "roar": 900,
	"step_legs": 70, "step_lads": 90, "step_wheels": 200, "step_tracks": 200, "step_hover": 200, "step_air": 200, "tree_falls": 200, "arrives": 200, "lads_grunt": 500,
}

static var instance: SoundBox

## From 0 to 1.
var volume := 0.8:
	set(value):
		volume = clampf(value, 0.0, 1.0)
		_apply()
var muted := false:
	set(value):
		muted = value
		_apply()

var _players: Array[AudioStreamPlayer] = []
var _started: Array[int] = []      ## When each player was last given something, in milliseconds.
var _takes := {}                   ## Name to its streams. Empty for one with no file.
var _newest := {}                  ## Name to which take was heard last.
var _last := {}                    ## Name to when it was last played, in milliseconds.
var _spoke := -1                   ## The frame in which anything last asked for a sound.
## Its own luck, so that sounds never change what a seed gives anybody else.
var _rng := RandomNumberGenerator.new()


## Plays a sound, if there is one and something to play it.
static func cue(name: String, how := {}) -> void:
	if is_instance_valid(instance):
		instance.play(name, how)


func _enter_tree() -> void:
	instance = self
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().node_added.connect(_listen)


func _ready() -> void:
	# Many at once are held down to this, so they can't clip.
	if AudioServer.get_bus_effect_count(0) == 0:
		var limiter := AudioEffectHardLimiter.new()
		limiter.ceiling_db = -1.0
		AudioServer.add_bus_effect(0, limiter)
	for i in VOICES:
		var player := AudioStreamPlayer.new()
		add_child(player)
		_players.append(player)
		_started.append(0)
	_apply()


func _exit_tree() -> void:
	get_tree().node_added.disconnect(_listen)
	for player in _players:
		player.stop()
	if instance == self:
		instance = null


func _apply() -> void:
	AudioServer.set_bus_mute(0, muted or volume <= 0.0)
	AudioServer.set_bus_volume_linear(0, maxf(volume, 0.001))
	changed.emit()


# ---- Playing ----

## `how` can have `loud` and `pitch`, which are 1 for as it is, and `long`, in seconds.
func play(name: String, how := {}) -> void:
	_spoke = Engine.get_process_frames()
	asked.emit(name)
	var now := Time.get_ticks_msec()
	if muted or volume <= 0.0 or now - int(_last.get(name, -10_000)) < int(GAPS.get(name, GAP)):
		return
	var stream := _next_take(name)
	if stream == null:
		return
	_last[name] = now
	var which := _free_player()
	_started[which] = now
	var player := _players[which]
	if player.has_meta("fade"):
		(player.get_meta("fade") as Tween).kill()
		player.remove_meta("fade")
	var varies: float = VARIES_BY.get(name, VARIES)
	player.stream = stream
	player.volume_db = float(LEVELS.get(name, LEVEL)) + linear_to_db(clampf(how.get("loud", 1.0), 0.01, 2.0))
	player.pitch_scale = float(how.get("pitch", 1.0)) * _rng.randf_range(1.0 - varies, 1.0 + varies)
	player.play()
	if how.has("long"):
		var fade := create_tween()
		fade.tween_interval(how.long)
		fade.tween_property(player, "volume_db", -60.0, 0.25).set_ease(Tween.EASE_IN)
		fade.tween_callback(player.stop)
		player.set_meta("fade", fade)


func _free_player() -> int:
	var oldest := 0
	for i in _players.size():
		if not _players[i].playing:
			return i
		if _started[i] < _started[oldest]:
			oldest = i
	return oldest


## Every take of a sound. They're read the first time they're wanted.
func takes(name: String) -> Array:
	if not _takes.has(name):
		var found: Array = []
		var path := "%s%s.ogg" % [FOLDER, name]
		while ResourceLoader.exists(path):
			var stream := load(path) as AudioStream
			if stream != null:
				found.append(stream)
			path = "%s%s_%d.ogg" % [FOLDER, name, found.size() + 1]
			if stream == null:
				break
		_takes[name] = found
	return _takes[name]


func _next_take(name: String) -> AudioStream:
	var all := takes(name)
	if all.is_empty():
		return null
	var which := _rng.randi() % all.size()
	if all.size() > 1 and _newest.has(name):
		# Any of the others, all equally likely.
		which = (int(_newest[name]) + 1 + _rng.randi() % (all.size() - 1)) % all.size()
	_newest[name] = which
	return all[which]


# ---- Buttons ----

func _listen(node: Node) -> void:
	var button := node as BaseButton
	if button == null or button.has_meta("clicks"):
		return
	button.set_meta("clicks", true)
	var name := "tab" if button.toggle_mode else "click"
	button.pressed.connect(func() -> void: _click.call_deferred(name))


## Once everything the button does is done.
func _click(name: String) -> void:
	if _spoke != Engine.get_process_frames():
		play(name)
