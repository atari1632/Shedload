class_name Thumb
extends TextureRect
## A small picture of a part or an icon, in sharp pixels, to put on a card or a button.
##
##     card.add_child(Thumb.new(Thumb.part("weapon", "laser")))
##     button.icon = Thumb.icon("heat_sink")
##
## Parts are shown as they're painted for the field, standing still.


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


## An icon by its name, which for a mod is its id. Null if nobody has painted it.
static func icon(name: String) -> Texture2D:
	return Art.picture("icons/" + name)


## `kind` is "chassis", "body" or "weapon", as in the rules. Null if it isn't painted.
static func part(kind: String, id: String) -> Texture2D:
	return Painted.portrait("%s_%s" % ["arm" if kind == "weapon" else kind, id])
