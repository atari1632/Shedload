extends Control


func _ready() -> void:
	var words := Label.new()
	words.text = Game.new().hello()
	words.position = Vector2(40, 40)
	add_child(words)
