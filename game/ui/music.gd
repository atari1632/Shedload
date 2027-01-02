class_name MusicBox
extends Node
## The music behind everything: a theme for the front door and the garage, and a song for
## each run. The files are in `res://audio/music`. `App` has the only one, and says what to
## play as it changes screens.
##
## One song fades into the next. Asked for the one that's already playing, it carries on.
## It goes through the master volume as well as its own, so the mute turns it off too.

## The volume is different now.
signal changed

const FOLDER := "res://audio/music/"
const THEME := "theme"
## A run keeps one of these from start to finish, and the next run gets the next one.
const SONGS: Array[String] = ["run_1", "run_2", "run_3"]
## The second each goes back to from its end. The ends are blended into what comes before it.
const LOOPS := {"theme": 63.332667, "run_1": 15.822667, "run_2": 39.837667, "run_3": 33.512667}
const BUS := "Music"
## In decibels, so that at half volume it sits under the other sounds.
const LEVEL := -4.0
const SILENT := -60.0

## From 0 to 1.
var volume := 0.5:
	set(value):
		volume = clampf(value, 0.0, 1.0)
		_apply()
		changed.emit()
## The name of what's playing.
var playing := ""

var _players: Array[AudioStreamPlayer] = []    ## Two, so that one song can fade into another.
var _front := 0
var _fade: Tween


## The song for a run, counting from how many have been finished.
static func song(runs: int) -> String:
	return SONGS[posmod(runs, SONGS.size())]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if AudioServer.get_bus_index(BUS) < 0:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, BUS)
	for i in 2:
		var player := AudioStreamPlayer.new()
		player.bus = BUS
		# A browser would rather play a whole song by itself, but then it goes back to the very
		# beginning and not to where the loop starts.
		player.playback_type = AudioServer.PLAYBACK_TYPE_STREAM
		add_child(player)
		_players.append(player)
	_apply()


func _exit_tree() -> void:
	for player in _players:
		player.stop()


func play(name: String) -> void:
	if name == playing:
		return
	playing = name
	var old := _players[_front]
	_front = 1 - _front
	var fresh := _players[_front]
	# A fade still running would stop a player that's about to be used.
	if _fade != null:
		_fade.kill()
	fresh.stop()
	_fade = create_tween().set_parallel()
	_fade.tween_property(old, "volume_db", SILENT, 1.8).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	_fade.tween_callback(old.stop).set_delay(1.8)
	var stream := load(FOLDER + name + ".ogg") as AudioStreamOggVorbis
	if stream == null:
		return
	stream.loop = true
	stream.loop_offset = LOOPS[name]
	fresh.stream = stream
	fresh.volume_db = SILENT
	fresh.play()
	_fade.tween_property(fresh, "volume_db", LEVEL, 1.6).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)


func _apply() -> void:
	var bus := AudioServer.get_bus_index(BUS)
	if bus < 0:
		return
	AudioServer.set_bus_mute(bus, volume <= 0.0)
	AudioServer.set_bus_volume_linear(bus, maxf(volume, 0.001))
