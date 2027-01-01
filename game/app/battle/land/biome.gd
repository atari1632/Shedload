class_name Biome
extends RefCounted
## What one kind of country looks like, and what the things in it are called. The rules know four
## kinds of ground and three things that stand on it, wherever a map is. This is what they turn out
## to be. An area's script says which biome it has.
##
##     Biome.of("snow").trees               ## the models that stand where the rules have a tree
##     Biome.words(area)                    ## ["Cold. You lose 5 more heat every turn."]
##
## `ground` is what grass, road, mud and water are called, and `things` is scrub, trees and walls.
## `reach` marks where the mech can go, where the usual colour wouldn't show. `air` is what drifts
## about, if anything does: see `Weather`.
##
## `cloud` is the storm that comes up the strip from behind the mech: what it's called, the two
## colours of its puffs, the colour it marks the ground with, what flies about in it and whether
## there's lightning. See `CloudWall`.
##
## `trees`, `scrub` and `walls` are models, without "prop_". So is the last of each of `trifles`,
## which are only for show: [kind of ground, how likely on one tile, how many, model]. `shore` stands in
## the edge of the water, and `afloat` floats on it. `tufts` is how much grass there is on a tile
## of each kind of ground, and `blades` its three colours: usual, dry and up on a ledge. `stone`
## colours the loose stones.
##
## The rest goes straight to the shaders: `land` to `ground.gdshader`, with the names of
## three pictures from `res://land`, `cut` to `cut.gdshader`, `water` to `water.gdshader` and
## `fall.gdshader`, and `sky` to `Daylight`. Anything that's left out is as it is in `grass`.

const PLAIN := "grass"

const ALL := {
	"grass": {
		"cloud": {"name": "pollen storm", "first": Color(0.8, 0.76, 0.4, 0.6), "other": Color(0.56, 0.62, 0.32, 0.56), "mark": Color(0.9, 0.82, 0.25), "specks": "wall_pollen"},
		"ground": ["Grass", "Road", "Mud", "Water"], "things": ["Scrub", "Tree", "Ruin"], "air": "",
		"trees": ["tree_oak", "tree_leaning", "tree_pine", "tree_mossy", "tree_wide", "tree_autumn", "tree_willow", "tree_twin"],
		"scrub": ["scrub_bush", "scrub_fern", "scrub_round", "scrub_flowers", "scrub_brambles"],
		"walls": ["rock_wall", "rock_concrete", "rock_boulders", "rock_truck", "rock_scrapheap"],
		"trifles": [[0, 0.07, 4, "flower_white"], [0, 0.06, 4, "flower_yellow"], [0, 0.04, 1, "mushrooms"], [0, 0.05, 1, "pebbles"], [0, 0.015, 1, "bones"], [0, 0.015, 1, "shell_cases"], [1, 0.12, 1, "pebbles"], [1, 0.08, 1, "shell_cases"], [2, 0.2, 1, "pebbles"], [2, 0.1, 1, "bones"]],
		"shore": "reeds", "afloat": "lily", "tufts": [19, 2, 2, 0],
	},
	"dunes": {
		"cloud": {"name": "dust wall", "first": Color(0.88, 0.66, 0.36, 0.74), "other": Color(0.66, 0.44, 0.23, 0.7), "mark": Color(0.85, 0.4, 0.12), "specks": "wall_sand"},
		"ground": ["Sand", "Old road", "Soft sand", "Tar"], "things": ["Thorns", "Tree or cactus", "Rock"], "air": "sand",
		"trees": ["tree_saguaro", "tree_saguaro", "tree_barrel_cactus", "tree_bleached"],
		"scrub": ["scrub_thorns", "scrub_prickly_pear", "scrub_tumbleweed"],
		"walls": ["rock_sandstone", "rock_mesa", "rock_sand_bunker", "rock_sandstone"],
		"trifles": [[0, 0.05, 2, "pebbles"], [0, 0.03, 1, "bones"], [0, 0.012, 1, "cow_skull"], [1, 0.1, 1, "pebbles"], [1, 0.06, 1, "shell_cases"], [2, 0.1, 1, "bones"]],
		"shore": "", "afloat": "", "tufts": [1, 0, 0, 0], "blades": [Color("9a8148"), Color("b3985a"), Color("a88f52")], "stone": Color("a87c4c"),
		"land": {"grass": "sand", "mud": "sand", "green": Color("c79b5c"), "green_dry": Color("dcb878"), "green_high": Color("e2c189"), "asphalt": Color("8d7a60"), "dirt": Color("9a6a3c"), "silt": Color("2c2620"), "earth": Color("b0703c"), "earth_high": Color("cf965a"), "moss": 0.0, "wet_mud": 0.0},
		"cut": {"turf": Color("d9b272"), "topsoil": Color("b98448"), "clay": Color("c4713a"), "sand": Color("e0b878"), "blue_clay": Color("a5583a"), "rock": Color("7a4634"), "seam": Color("1c1814"), "hang": 0.5},
		"water": {"shallow": Color("2e251c"), "deep": Color("0c0a0a"), "foam": Color("5a4a38"), "murk": 60.0},
		"sky": {"sun": Color("fff0cc"), "energy": 1.95, "turned": Vector3(-56, -34, 0), "top": Color("6fa0b8"), "horizon": Color("ecd3a0"), "below": Color("a87c50"), "ambient": 0.85},
	},
	"coast": {
		"cloud": {"name": "sea squall", "first": Color(0.5, 0.62, 0.72, 0.76), "other": Color(0.24, 0.36, 0.5, 0.74), "mark": Color(0.16, 0.42, 0.66), "specks": "wall_rain"},
		"ground": ["Beach", "Boardwalk", "Wet silt", "Sea"], "things": ["Dune grass", "Palm", "Rock"], "air": "", "reach": Color("0f6f8c"),
		"trees": ["tree_palm", "tree_palm_bent", "tree_palm", "tree_torn_sail"],
		"scrub": ["scrub_dune_grass", "scrub_dune_grass", "scrub_seaweed"],
		"walls": ["rock_sea_rocks", "rock_rowing_boat", "rock_tetrapod", "rock_sea_rocks"],
		"trifles": [[0, 0.1, 1, "shells"], [0, 0.05, 1, "pebbles"], [0, 0.02, 1, "bones"], [2, 0.18, 1, "shells"], [2, 0.12, 2, "pebbles"]],
		"shore": "", "afloat": "", "tufts": [2, 0, 0, 0], "blades": [Color("8a9a5c"), Color("b0a868"), Color("9aa866")], "stone": Color("8c8576"),
		"land": {"grass": "sand", "road": "boards", "green": Color("cdb98c"), "green_dry": Color("dfcfa4"), "green_high": Color("d3c794"), "asphalt": Color("a08a6c"), "dirt": Color("6d6454"), "silt": Color("a89a74"), "earth": Color("9a8260"), "earth_high": Color("b8a07a"), "moss": 0.25},
		"cut": {"turf": Color("d6c49a"), "topsoil": Color("c0a878"), "clay": Color("a88a60"), "sand": Color("e2d2a8"), "blue_clay": Color("5f7c84"), "rock": Color("4a5a62"), "seam": Color("263238"), "tar": Color("6a543c"), "hardcore": Color("8a7454"), "hang": 0.5},
		"water": {"shallow": Color("58c0b4"), "deep": Color("125a78"), "foam": Color("f4faf4")},
		"sky": {"sun": Color("fff2d8"), "energy": 1.8, "turned": Vector3(-52, -30, 0), "top": Color("4f9cc8"), "horizon": Color("d4ecec"), "below": Color("3a8494"), "ambient": 0.95},
	},
	"snow": {
		"cloud": {"name": "ice storm", "first": Color(0.9, 0.95, 1.0, 0.8), "other": Color(0.52, 0.68, 0.9, 0.76), "mark": Color(0.2, 0.44, 0.86), "specks": "wall_snow"},
		"ground": ["Snow", "Cleared road", "Slush", "Icy water"], "things": ["Frozen scrub", "Fir", "Rock and ice"], "air": "snow", "reach": Color("0f6f8c"),
		"trees": ["tree_fir", "tree_fir_twin", "tree_fir", "tree_bare_snow"],
		"scrub": ["scrub_snow_bush", "scrub_frozen_twigs"],
		"walls": ["rock_ice_block", "rock_snow_rocks", "rock_snow_tank", "rock_snow_rocks"],
		"trifles": [[0, 0.05, 1, "ice_shards"], [0, 0.03, 1, "pebbles"], [1, 0.1, 1, "shell_cases"], [2, 0.16, 1, "ice_shards"]],
		"shore": "ice_shards", "afloat": "ice_shards", "tufts": [0, 0, 0, 0], "stone": Color("8c9aa8"),
		"land": {"grass": "snow", "green": Color("cfdeea"), "green_dry": Color("e2ecf4"), "green_high": Color("eef5fa"), "asphalt": Color("7c858e"), "dirt": Color("7f95a8"), "silt": Color("3c5468"), "earth": Color("6d8296"), "earth_high": Color("93a8ba"), "moss": 0.0},
		"cut": {"turf": Color("eaf3fa"), "topsoil": Color("a9c4d8"), "clay": Color("7d9cb6"), "sand": Color("cfe2ee"), "blue_clay": Color("5f86a8"), "rock": Color("46586c"), "seam": Color("243448"), "hang": 2.1},
		"water": {"shallow": Color("4f8aa4"), "deep": Color("0c2a48"), "foam": Color("f2fafd")},
		"sky": {"sun": Color("f0ecff"), "energy": 1.4, "turned": Vector3(-34, -48, 0), "top": Color("7c9cc0"), "horizon": Color("d6e0ec"), "below": Color("7c94b0"), "ambient": 0.85, "saturation": 1.0},
	},
	"city": {
		"cloud": {"name": "smog bank", "first": Color(0.62, 0.54, 0.34, 0.72), "other": Color(0.4, 0.35, 0.26, 0.7), "mark": Color(0.9, 0.7, 0.18), "specks": "wall_smog"},
		"ground": ["Pavement", "Road", "Rubble", "Canal"], "things": ["Hedge and litter", "Tree or post", "Ruin"], "air": "",
		"trees": ["tree_lamp_post", "tree_street_tree", "tree_street_tree", "tree_road_sign"],
		"scrub": ["scrub_hedge", "scrub_bin_bags", "scrub_hedge"],
		"walls": ["rock_brick_ruin", "rock_brick_ruin", "rock_phone_box", "rock_dead_car"],
		"trifles": [[0, 0.12, 1, "litter"], [0, 0.03, 1, "pebbles"], [1, 0.1, 1, "litter"], [1, 0.06, 1, "shell_cases"], [2, 0.25, 2, "pebbles"], [2, 0.15, 1, "litter"]],
		"shore": "", "afloat": "", "tufts": [2, 0, 1, 0], "blades": [Color("5c6a34"), Color("7a7840"), Color("687640")], "stone": Color("7c6a5c"),
		"land": {"grass": "paving", "mud": "rock", "green": Color("85858a"), "green_dry": Color("9a958c"), "green_high": Color("a8a49c"), "asphalt": Color("484950"), "dirt": Color("86604e"), "silt": Color("3c423a"), "earth": Color("7c6a5a"), "earth_high": Color("948674"), "moss": 0.3, "ragged": 0.12, "second": 0.0, "wet_mud": 0.0},
		"cut": {"turf": Color("a29a8a"), "topsoil": Color("6b5a4c"), "clay": Color("96503a"), "sand": Color("a89a84"), "blue_clay": Color("5c564e"), "rock": Color("443f3c"), "seam": Color("1e1c1c"), "tar": Color("2c2c30"), "hang": 0.35},
		"water": {"shallow": Color("4c7860"), "deep": Color("14302a"), "foam": Color("c4d0b4")},
		"sky": {"sun": Color("ffe8cc"), "energy": 1.6, "turned": Vector3(-40, -44, 0), "top": Color("7c8c9c"), "horizon": Color("d4ccc0"), "below": Color("6c6862"), "ambient": 0.9, "saturation": 0.96},
	},
	"bog": {
		"cloud": {"name": "acid cloud", "first": Color(0.68, 0.92, 0.18, 0.62), "other": Color(0.38, 0.6, 0.1, 0.64), "mark": Color(0.78, 1.0, 0.18), "specks": "wall_acid"},
		"ground": ["Moss", "Boards", "Black mud", "Acid"], "things": ["Reeds", "Giant toadstool", "Ruin"], "air": "spores",
		"trees": ["tree_giant_toadstool", "tree_pale_toadstools", "tree_hung_tree", "tree_giant_toadstool"],
		"scrub": ["scrub_bulrushes", "scrub_violet_fern"],
		"walls": ["rock_acid_drums", "rock_drain_pipe", "rock_mossy_stone", "rock_mossy_stone"],
		"trifles": [[0, 0.12, 1, "glow_caps"], [0, 0.06, 1, "mushrooms"], [0, 0.02, 1, "bones"], [2, 0.2, 1, "glow_caps"], [2, 0.08, 1, "bones"]],
		"shore": "reeds", "afloat": "", "tufts": [14, 1, 3, 0], "blades": [Color("4c5a24"), Color("5e4a5c"), Color("6c7a34")], "stone": Color("4e4a50"),
		"land": {"road": "boards", "green": Color("4f5c28"), "green_dry": Color("64504e"), "green_high": Color("6e7a34"), "asphalt": Color("7e6c4a"), "dirt": Color("4a3050"), "silt": Color("5a6a1c"), "earth": Color("54432f"), "earth_high": Color("6a5a48"), "moss": 0.9},
		"cut": {"turf": Color("4f5c28"), "topsoil": Color("30202e"), "clay": Color("58404a"), "sand": Color("6a7a34"), "blue_clay": Color("4a3a56"), "rock": Color("35303c"), "seam": Color("8ab42a"), "tar": Color("4a3c2a"), "hardcore": Color("5c4c36"), "hang": 1.5, "seam_glow": 0.35},
		"water": {"shallow": Color("b4d83a"), "deep": Color("6a9a1c"), "foam": Color("d4ee6c"), "glow": 0.28, "murk": 30.0},
		"sky": {"sun": Color("e6e4a4"), "energy": 1.25, "turned": Vector3(-46, -38, 0), "top": Color("5c5470"), "horizon": Color("9aa070"), "below": Color("4a4a52"), "ambient": 0.85, "lamp": 0.4},
	},
	"moor": {
		"cloud": {"name": "thunderstorm", "first": Color(0.36, 0.34, 0.48, 0.76), "other": Color(0.21, 0.21, 0.31, 0.74), "mark": Color(0.62, 0.55, 1.0), "specks": "wall_rain", "flashes": true},
		"ground": ["Heather", "Track", "Peat", "Black water"], "things": ["Gorse", "Tree or pole", "Standing stone"], "air": "rain",
		"trees": ["tree_pole", "tree_wind_tree", "tree_wind_tree", "tree_small_pylon"],
		"scrub": ["scrub_heather", "scrub_gorse", "scrub_heather"],
		"walls": ["rock_standing_stone", "rock_dolmen", "rock_moor_wall", "rock_standing_stone"],
		"trifles": [[0, 0.1, 2, "cotton_grass"], [0, 0.06, 1, "pebbles"], [0, 0.015, 1, "bones"], [1, 0.12, 1, "pebbles"], [2, 0.15, 1, "cotton_grass"], [2, 0.06, 1, "bones"]],
		"shore": "reeds", "afloat": "", "tufts": [17, 2, 2, 0], "blades": [Color("6b5478"), Color("6a6a48"), Color("8a6a9c")], "stone": Color("7a7680"),
		"land": {"green": Color("5e5468"), "green_dry": Color("66664c"), "green_high": Color("7c6090"), "asphalt": Color("8c8274"), "dirt": Color("3c2c28"), "silt": Color("2c2a2c"), "earth": Color("5a4c4c"), "earth_high": Color("78727a"), "moss": 0.5},
		"cut": {"turf": Color("6a5478"), "topsoil": Color("241a18"), "clay": Color("40302c"), "sand": Color("6c6058"), "blue_clay": Color("5a5a68"), "rock": Color("44444e"), "seam": Color("1a1a20"), "hang": 1.3},
		"water": {"shallow": Color("3c4a60"), "deep": Color("0c121c"), "foam": Color("a4b0c4")},
		"sky": {"sun": Color("d8dcf4"), "energy": 1.25, "turned": Vector3(-42, -52, 0), "top": Color("4a4e66"), "horizon": Color("a49eb4"), "below": Color("4c4a5c"), "ambient": 0.95, "lamp": 0.5},
	},
	"mine": {
		"cloud": {"name": "rockfall dust", "first": Color(0.46, 0.4, 0.36, 0.76), "other": Color(0.25, 0.24, 0.3, 0.76), "mark": Color(0.86, 0.72, 0.55), "specks": "wall_grit"},
		"ground": ["Bare rock", "Haul road", "Spoil", "Deep water"], "things": ["Rubble", "Crystal or pillar", "Boulder"], "air": "dust",
		"trees": ["tree_crystals", "tree_crystals_violet", "tree_stalagmites", "tree_pit_prop"],
		"scrub": ["scrub_spoil", "scrub_glow_mushrooms", "scrub_spoil"],
		"walls": ["rock_blue_boulder", "rock_coal_heap", "rock_ore_crusher", "rock_blue_boulder"],
		"trifles": [[0, 0.1, 1, "crystal_bits"], [0, 0.08, 2, "pebbles"], [0, 0.015, 1, "bones"], [1, 0.08, 1, "pebbles"], [2, 0.2, 2, "pebbles"], [2, 0.1, 1, "crystal_bits"]],
		"shore": "crystal_bits", "afloat": "", "tufts": [0, 0, 0, 0], "stone": Color("4c6078"),
		"land": {"grass": "rock", "green": Color("535f74"), "green_dry": Color("66707e"), "green_high": Color("7a909e"), "asphalt": Color("6c6054"), "dirt": Color("54443a"), "silt": Color("1c2c38"), "earth": Color("3e4860"), "earth_high": Color("566a84"), "moss": 0.0, "wet_mud": 0.2},
		"cut": {"turf": Color("54708c"), "topsoil": Color("34425a"), "clay": Color("44587a"), "sand": Color("6c8ca4"), "blue_clay": Color("2c3c56"), "rock": Color("222c42"), "seam": Color("4cd8d0"), "hang": 0.4, "seam_glow": 0.9},
		"water": {"shallow": Color("2c7c84"), "deep": Color("06202c"), "foam": Color("a0f0ec"), "glow": 0.05},
		"sky": {"sun": Color("bcd4ff"), "energy": 1.0, "turned": Vector3(-58, -30, 0), "top": Color("1c2438"), "horizon": Color("46587c"), "below": Color("0e1420"), "ambient": 1.15, "exposure": 1.12, "saturation": 1.12, "lamp": 1.3},
	},
	"ash": {
		"cloud": {"name": "ash cloud", "first": Color(0.24, 0.2, 0.2, 0.8), "other": Color(0.42, 0.22, 0.15, 0.72), "mark": Color(1.0, 0.42, 0.1), "specks": "wall_cinders"},
		"ground": ["Ash", "Old road", "Hot cinders", "Lava"], "things": ["Burnt scrub", "Burnt tree", "Black rock"], "air": "embers",
		"trees": ["tree_burnt", "tree_burnt", "tree_burnt_stump", "tree_smoker"],
		"scrub": ["scrub_burnt_bush", "scrub_ember_plant"],
		"walls": ["rock_obsidian", "rock_basalt_columns", "rock_lava_boulder", "rock_basalt_columns"],
		"trifles": [[0, 0.08, 1, "cinders"], [0, 0.05, 1, "pebbles"], [0, 0.03, 1, "bones"], [1, 0.08, 1, "pebbles"], [2, 0.3, 1, "cinders"]],
		"shore": "", "afloat": "", "tufts": [1, 0, 0, 0], "blades": [Color("3a3432"), Color("5a4a3c"), Color("4a4240")], "stone": Color("3a3638"),
		"land": {"grass": "ash", "mud": "rock", "green": Color("50535e"), "green_dry": Color("6a6a70"), "green_high": Color("82807e"), "asphalt": Color("787674"), "dirt": Color("3a2a28"), "silt": Color("2a1c18"), "earth": Color("3c3234"), "earth_high": Color("564c4a"), "moss": 0.0, "wet_mud": 0.0, "ember": Color("ff5a14")},
		"cut": {"turf": Color("6c686a"), "topsoil": Color("2e282a"), "clay": Color("4a3c3a"), "sand": Color("7a6a60"), "blue_clay": Color("362e32"), "rock": Color("241e22"), "seam": Color("ff6a1c"), "hang": 0.6, "seam_glow": 2.2},
		"water": {"shallow": Color("ff7a1a"), "deep": Color("5c0f06"), "foam": Color("ffc04a"), "glow": 1.15, "murk": 90.0},
		"sky": {"sun": Color("ffd4b0"), "energy": 1.45, "turned": Vector3(-38, -46, 0), "top": Color("3c2c34"), "horizon": Color("c4704a"), "below": Color("2c1a1c"), "ambient": 0.85, "lamp": 1.2},
	},
	"works": {
		"cloud": {"name": "scalding steam", "first": Color(0.92, 0.9, 0.86, 0.62), "other": Color(0.7, 0.66, 0.6, 0.6), "mark": Color(1.0, 0.62, 0.22), "specks": "wall_sparks"},
		"ground": ["Steel plate", "Works road", "Oily floor", "Coolant"], "things": ["Scrap", "Tall machinery", "Machine"], "air": "sparks",
		"trees": ["tree_works_lamp", "tree_robot_arm", "tree_valve_stack"],
		"scrub": ["scrub_cable_coil", "scrub_scrap_bits"],
		"walls": ["rock_boiler_tank", "rock_crates", "rock_engine_block"],
		"trifles": [[0, 0.1, 1, "nuts_bolts"], [0, 0.02, 1, "shell_cases"], [1, 0.08, 1, "nuts_bolts"], [2, 0.15, 1, "nuts_bolts"]],
		"shore": "", "afloat": "", "tufts": [0, 0, 0, 0], "stone": Color("5c5a5c"),
		"land": {"grass": "plates", "mud": "plates", "green": Color("66757f"), "green_dry": Color("7a8084"), "green_high": Color("8f9a9e"), "asphalt": Color("42444c"), "dirt": Color("40342e"), "silt": Color("2c3a30"), "earth": Color("5c626c"), "earth_high": Color("787c80"), "moss": 0.0, "ragged": 0.08, "second": 0.0, "wet_mud": 1.0},
		"cut": {"turf": Color("8c969c"), "topsoil": Color("5c6068"), "clay": Color("7a4a34"), "sand": Color("8a8c8c"), "blue_clay": Color("4c5058"), "rock": Color("34363c"), "seam": Color("d08a2c"), "tar": Color("2c2c32"), "hang": 0.25, "seam_glow": 0.5},
		"water": {"shallow": Color("6cae70"), "deep": Color("1c4a38"), "foam": Color("c8f0b8"), "glow": 0.12},
		"sky": {"sun": Color("ffe6cc"), "energy": 1.45, "turned": Vector3(-46, -36, 0), "top": Color("4a4a54"), "horizon": Color("a48870"), "below": Color("38343a"), "ambient": 0.95, "saturation": 0.98, "lamp": 0.55},
	},
}


## Everything about one of them. An area with a biome nobody has made yet gets the plain one.
static func of(id: String) -> Dictionary:
	return ALL.get(id, ALL[PLAIN])


## The colour to say it in.
static func tint(area: Dictionary) -> Color:
	return Look.HEAT if area.cooling < 0 else Look.GUARD


## Everything that's unusual about an area. Often nothing.
static func words(area: Dictionary) -> Array[String]:
	var all := weather(area)
	if area.twist.kind != "":
		all.append(twist(area.twist))
	return all


## Only what goes on all the time: "Hot. You lose 4 less heat every turn."
static func weather(area: Dictionary) -> Array[String]:
	var all: Array[String] = []
	if area.cooling > 0:
		all.append("Cold. You lose %d more heat every turn." % area.cooling)
	elif area.cooling < 0:
		all.append("Hot. You lose %d less heat every turn." % -area.cooling)
	if area.sight < area.usual_sight:
		all.append("They only notice you within %d tiles, not %d." % [area.sight, area.usual_sight])
	elif area.sight > area.usual_sight:
		all.append("They notice you from %d tiles away, not %d." % [area.sight, area.usual_sight])
	return all


## What an area does that no other does, and what to do about it.
static func twist(t: Dictionary) -> String:
	match t.kind:
		"tide": return "Tidal. Every %s turn the sea comes in over the low ground: %d damage to your chassis and body, unless you float or are up on a ledge." % [nth(t.every), t.damage]
		"storm": return "Sandstorms. Every %s turn nothing shoots further than %d tiles, and the wind from the far edge blows you back %d, unless there's something solid to keep it off." % [nth(t.every), t.reach, t.blows]
		"rain": return "Acid rain. Every %s turn it eats into every part of you, unless you're beside a tree." % nth(t.every)
		"gap": return "The road has fallen in, twice. Jump Jets clear a gap, and so does a run-up of %d moves. Otherwise it's a long way round, and one tile wide." % t.run
		"ice": return "Ice. Every move ends with a slide of one tile, and you can't pick which way, unless you have grip or spikes, or hover."
		"eruption": return "The mountain throws rocks every %s turn, and one is always for you. Don't be there, and don't stay near the fires." % nth(t.every)
		"wires": return "Live wires. Every %s turn they stop whoever touches them, do %d damage, and leave them stuck." % [nth(t.every), t.damage]
		"dark": return "Pitch dark. Nothing shoots further than %d tiles, unless it can see through smoke." % t.reach
		"learns": return "They learn. The rest take %d%% less from whatever kind of damage beat the last one, so bring two kinds." % t.less
	return ""


## The same in a battle: what's next, when, and what it does.
static func next(t: Dictionary) -> String:
	match t.kind:
		"gap": return "The road has fallen in. Leap it with a run-up of %d, or go round." % t.run
		"ice": return "Ice. Every move ends in a slide of one tile, any way at all." if t.slides else "Ice, but this mech won't slide on it."
		"dark": return "Pitch dark. Nothing shoots further than %d tiles." % t.reach
		"learns": return "They're ready for %s: %d%% less." % [Words.DAMAGE[t.learnt], t.less] if t.learnt != "" else "They learn from whatever beats the first of them."
	if t.in < 0:
		return ""
	var what: String = {"tide": "the sea comes in", "storm": "the storm hits", "rain": "it rains acid", "eruption": "rocks come down", "wires": "the power comes on"}[t.kind]
	var when: String = "As this turn ends, %s." if t.in == 0 else "Next turn, %s." if t.in == 1 else "%d turns until %%s." % t.in
	var does: String = {"tide": "Be up on a ledge, or float.", "storm": "Nothing shoots past %d tiles. Stand behind something solid." % t.get("reach", 0), "rain": "Be beside a tree.", "eruption": "One is for you.", "wires": "Don't be under a wire."}[t.kind]
	return "%s %s" % [when % what, does]


## What the storm coming up the strip is doing, for a mech in column `x`, and whether it's bad
## news. Empty where none comes.
static func brewing(id: String, cloud: Dictionary, x: int) -> Array:
	var name: String = of(id).cloud.name
	var said := name.left(1).to_upper() + name.substr(1)
	if cloud.stops == 0:
		return ["", false]
	if cloud.front == 0 and cloud.next == 0:
		return ["%s on turn %d. Keep moving." % [said, cloud.from], false]
	if x < cloud.front:
		var does: String = ["End the turn here and it takes a quarter of your body.", "Ending here again takes half your body.", "One more turn in it finishes you."][mini(cloud.caught, 2)]
		return ["You're in the %s. %s" % [name, does], true]
	if x < cloud.next:
		return ["The %s covers this square next turn. Move on." % name, true]
	if cloud.front == 0:
		return ["%s next turn, over the first %d squares." % [said, cloud.next], false]
	if cloud.front >= cloud.stops:
		return ["The %s has stopped." % name, false]
	return ["The %s is %s behind you." % [name, Words.count(x - int(cloud.front) + 1, "square")], false]


static func nth(n: int) -> String:
	return {2: "other", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}.get(n, "%dth" % n)


## Gives a material everything in a table, whatever it's called there.
static func paint(material: ShaderMaterial, values: Dictionary) -> void:
	for name: String in values:
		var value: Variant = values[name]
		material.set_shader_parameter(name, load("res://land/%s.png" % value) if value is String else value)
