class_name VolumeRow
extends HBoxContainer
## How loud the game is, and a box to turn it off. It goes in an AskBox:
##
##     AskBox.put(self, "Sound", VolumeRow.WORDS, [["Done", func() -> void: pass]], VolumeRow.new(app.sound))

const WORDS := "M turns it off and on, wherever you are."

var slider := HSlider.new()
var mute := CheckBox.new()

var _sound: SoundBox
var _words := Label.new()


func _init(sound: SoundBox) -> void:
	_sound = sound


func _ready() -> void:
	add_theme_constant_override("separation", 16)
	slider.max_value = 1.0
	slider.step = 0.05
	slider.custom_minimum_size = Vector2(300, 32)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_words.custom_minimum_size.x = 54
	mute.text = "Mute"
	for each: Control in [slider, _words, mute]:
		add_child(each)
	_show()
	slider.value_changed.connect(func(to: float) -> void:
		_sound.muted = false
		_sound.volume = to
		# So that you can hear how loud that is.
		SoundBox.cue("hit_metal"))
	mute.toggled.connect(func(on: bool) -> void: _sound.muted = on)
	_sound.changed.connect(_show)


func _show() -> void:
	slider.set_value_no_signal(_sound.volume)
	mute.set_pressed_no_signal(_sound.muted)
	_words.text = "%d%%" % roundi(_sound.volume * 100)
	_words.modulate = Color(1, 1, 1, 0.4) if _sound.muted else Color.WHITE
