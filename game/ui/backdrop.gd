class_name Backdrop
extends Control
## A painted picture that fills the whole screen, whatever shape that is.
##
##     add_child(Backdrop.new("title"))      ## res://art/title.png

var _sheet: Texture2D


func _init(name: String) -> void:
	_sheet = Art.picture(name)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _draw() -> void:
	if _sheet == null:
		return
	var whole := _sheet.get_size()
	var times := maxf(size.x / whole.x, size.y / whole.y)
	# What doesn't fit is lost at the left, where there's less to see.
	draw_texture_rect(_sheet, Rect2(Vector2(size.x - whole.x * times, 0), whole * times), false)
