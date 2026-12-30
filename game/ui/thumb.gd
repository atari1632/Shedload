class_name Thumb
extends TextureRect
## A small picture of a part or an icon, in sharp pixels, to put on a card or a button.
##
##     card.add_child(Thumb.new(Thumb.icon("heat_sink"), 2))


func _init(what: Texture2D = null, times := 1) -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_SCALE
	show_picture(what, times)


func show_picture(what: Texture2D, times := 1) -> void:
	texture = what
	size = what.get_size() * times if what != null else Vector2.ZERO
	custom_minimum_size = size


## An icon by its name, which for a component is its id. Null if nobody has painted it.
static func icon(name: String) -> Texture2D:
	return Art.picture("icons/" + name)

