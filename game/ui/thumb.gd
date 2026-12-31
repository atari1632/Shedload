class_name Thumb
extends TextureRect
## A small picture of a part or an icon, to put on a card or a button. They're all square, and
## shown in lots of 32 pixels, however large the picture itself is.
##
##     card.add_child(Thumb.new(Thumb.icon("heat_sink"), 2))

const SIDE := 32.0


func _init(what: Texture2D = null, times := 1) -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_SCALE
	show_picture(what, times)


func show_picture(what: Texture2D, times := 1) -> void:
	texture = what
	size = Vector2.ONE * SIDE * times if what != null else Vector2.ZERO
	custom_minimum_size = size


## An icon by its name, which for a component is its id. Null if there isn't one.
static func icon(name: String) -> Texture2D:
	return Art.picture("icons/" + name)
