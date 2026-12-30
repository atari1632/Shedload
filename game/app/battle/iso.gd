class_name Iso
extends RefCounted
## Where a place on the map is on screen, in the game's own small pixels.
##
##     Iso.at(Vector2(3.5, 2.5))        ## the middle of tile (3, 2)
##     Iso.at(Vector2(3.5, 2.5), 16)    ## 16 pixels above it
##     Iso.back(point)                  ## the place on the ground under a point
##
## `down` is the one setting that decides which way the strip runs: from top left to
## bottom right, or from bottom left to top right. Left and right stay true either way.

const HALF := Vector2(32, 16)
const LEDGE := 16.0
## More than any map is long, so that a depth is never below nothing.
const FAR := 128

static var down := true


static func at(place: Vector2, up := 0.0) -> Vector2:
	if down:
		return Vector2((place.x - place.y) * HALF.x, (place.x + place.y) * HALF.y - up)
	return Vector2((place.x + place.y) * HALF.x, (place.y - place.x) * HALF.y - up)


static func back(point: Vector2) -> Vector2:
	var a := point.x / HALF.x
	var b := point.y / HALF.y
	return Vector2(a + b, b - a) / 2 if down else Vector2(a - b, a + b) / 2


static func middle(cell: Vector2i, up := 0.0) -> Vector2:
	return at(Vector2(cell) + Vector2(0.5, 0.5), up)


## How near the viewer a tile is. Nearer ones are drawn over the rest.
static func depth(cell: Vector2i) -> int:
	return cell.x + cell.y if down else cell.y - cell.x + FAR


## A step in one of the four directions: 0 east, 1 south, 2 west, 3 north.
static func ahead(way: int) -> Vector2i:
	return [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)][posmod(way, 4)]


## The direction that's closest to a step across the map.
static func way(step: Vector2) -> int:
	if absf(step.x) >= absf(step.y):
		return 0 if step.x >= 0 else 2
	return 1 if step.y >= 0 else 3
