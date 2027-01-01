class_name SettingsRows
extends VBoxContainer
## How loud the game and its music are, and how much work goes into the picture. It goes in an AskBox:
##
##     SettingsRows.put(self, app)

var picks := {}
var music := HSlider.new()

var _app: App
var _how := Label.new()
var _music_words := Label.new()


static func put(over: Control, app: App) -> AskBox:
	return AskBox.put(over, "Settings", "M turns the sound off and on, wherever you are.", [["Done", func() -> void: pass]], SettingsRows.new(app))


func _init(app: App) -> void:
	_app = app


func _ready() -> void:
	add_theme_constant_override("separation", 14)
	_add("Sound", VolumeRow.new(_app.sound))
	_add("Music", _music_row())
	var row := HBoxContainer.new()
	for id: String in Picture.CHOICES:
		var pick := Button.new()
		pick.text = Picture.CHOICES[id]
		pick.theme_type_variation = "TagButton"
		pick.toggle_mode = true
		pick.add_theme_color_override("font_pressed_color", Look.HAZARD)
		pick.pressed.connect(func() -> void:
			_app.picture.choice = id
			_app.keep_picture()
			_show())
		picks[id] = pick
		row.add_child(pick)
	_add("Picture", row)
	_how.theme_type_variation = "FaintLabel"
	_how.custom_minimum_size.x = 520
	_how.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_how)
	_show()


func _add(words: String, what: Control) -> void:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = words
	label.custom_minimum_size.x = 84
	row.add_child(label)
	row.add_child(what)
	add_child(row)


## The music's own volume, on top of the one for everything.
func _music_row() -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	music.max_value = 1.0
	music.step = 0.05
	music.custom_minimum_size = Vector2(300, 32)
	music.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	music.value_changed.connect(func(to: float) -> void:
		_app.music.volume = to
		_show())
	_music_words.custom_minimum_size.x = 54
	row.add_child(music)
	row.add_child(_music_words)
	return row


func _process(_delta: float) -> void:
	_show()


func _show() -> void:
	music.set_value_no_signal(_app.music.volume)
	_music_words.text = "%d%%" % roundi(_app.music.volume * 100)
	for id: String in picks:
		(picks[id] as Button).set_pressed_no_signal(id == _app.picture.choice)
	var sharp := roundi(Picture.what("scale") * 100)
	var words := "It gives up a little sharpness whenever the computer can't keep up. The land is at %d%% now" % sharp if _app.picture.choice == "auto" else "The land is drawn at %d%%" % sharp
	words += ", at %d frames a second." % roundi(_app.picture.speed)
	if _how.text != words:
		_how.text = words
