class_name Compass
extends RefCounted
## Where a place on the map is in the world. A tile is one unit: x runs along the strip, and
## the map's y, across it, is the world's z.
##
##     Compass.at(Vector2(3.5, 2.5))       ## the middle of tile (3, 2)
##     Compass.middle(Vector2i(3, 2), 0.4) ## a little above it

## How far up high ground is.
const LEDGE := 0.5
## How far down water is.
const WET := -0.1
## How far round the viewer stands to begin with: at the corner between south and east.
const QUARTER := PI / 4


static func at(place: Vector2, up := 0.0) -> Vector3:
	return Vector3(place.x, up, place.y)


static func middle(cell: Vector2i, up := 0.0) -> Vector3:
	return Vector3(cell.x + 0.5, up, cell.y + 0.5)


## A step in one of the four directions: 0 east, 1 south, 2 west, 3 north.
static func ahead(way: int) -> Vector2i:
	return [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)][posmod(way, 4)]


## The same in the world.
static func forwards(way: int) -> Vector3:
	var step := ahead(way)
	return Vector3(step.x, 0, step.y)


## The direction that's closest to a step across the map.
static func way(step: Vector2) -> int:
	if absf(step.x) >= absf(step.y):
		return 0 if step.x >= 0 else 2
	return 1 if step.y >= 0 else 3


## How far round a machine is turned to face one of them. Models face along x.
static func turn(way: int) -> float:
	return -PI / 2 * way


## The same small random number every time for one tile.
static func luck(cell: Vector2i, which: int) -> float:
	return float(posmod(hash(Vector3i(cell.x, cell.y, which)), 1000)) / 1000.0
