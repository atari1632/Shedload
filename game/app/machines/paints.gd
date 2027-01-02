class_name Paints
extends RefCounted
## What the models are made of. Each material in a model is only a name, such as "paint" or
## "steel", from `palette.json`, and the game decides here what that looks like. So a coat of
## paint, or an enemy's rust, changes two of them and nothing else.
##
##     Paints.of("paint", "midnight")     ## your mech in one of the coats from `Coats`
##     Paints.of("paint", Paints.ENEMY)   ## the same part on somebody else's
##     Paints.of("leaf", Paints.SCENERY)  ## stirs in the wind, and can be seen through

const ENEMY := "enemy"
const SCENERY := "scenery"
const FILE := "res://app/machines/palette.json"

static var _palette := {}
static var _made := {}


## Everything the palette says about one of them, or {}.
static func facts(name: String) -> Dictionary:
	if _palette.is_empty():
		_palette = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _palette.get(name, {})


static func of(name: String, livery := "") -> Material:
	# Only two of them know what a coat is.
	var ours := name in ["paint", "paint_dark"]
	var key := [name, livery if ours or livery == SCENERY else ""]
	if not _made.has(key):
		_made[key] = _make(name, livery)
		# `Model` paints the same mesh again by what it was made of.
		(_made[key] as Material).resource_name = name
	return _made[key]


## The same paint with something mixed into it, for a browser, where things can't have values of
## their own. Whatever is in the same state shares one, so there are never many.
static func shaded(paint: Material, how: Dictionary) -> Material:
	var key := [paint, how]
	if not _made.has(key):
		var made: ShaderMaterial = paint.duplicate()
		for what: String in how:
			made.set_shader_parameter(what, how[what])
		_made[key] = made
	return _made[key]


static func forget() -> void:
	_made.clear()


static func _make(name: String, livery: String) -> Material:
	if livery == ENEMY:
		name = {"paint": "rust", "paint_dark": "rust_dark"}.get(name, name)
	var about := facts(name)
	if about.is_empty():
		push_warning("There's no paint called %s." % name)
		about = facts("steel")
	var made := ShaderMaterial.new()
	var colour := Color(about.colour)
	if about.has("clear"):
		made.shader = preload("res://app/machines/glass.gdshader")
		made.set_shader_parameter("clear", about.clear)
	else:
		made.shader = preload("res://app/machines/scenery.gdshader") if livery == SCENERY else preload("res://app/machines/machine.gdshader")
		made.set_shader_parameter("grain", preload("res://land/grain.png"))
		for each: String in ["metal", "rough", "wear", "grime"]:
			made.set_shader_parameter(each, about[each])
		made.set_shader_parameter("under", Color(about.under))
		made.set_shader_parameter("glow", about.get("glow", 0.0))
		if livery == SCENERY:
			made.set_shader_parameter("leafy", 1.0 if name.begins_with("leaf") else 0.0)
		elif name in ["paint", "paint_dark"]:
			colour = Coats.colour(colour, livery)
	made.set_shader_parameter("colour", colour)
	return made
