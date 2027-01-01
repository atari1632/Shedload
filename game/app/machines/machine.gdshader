shader_type spatial;
#include "res://app/machines/surface.gdshaderinc"

void vertex() {
	spot = VERTEX;
	out_of = NORMAL;
}

#include "res://app/machines/paintwork.gdshaderinc"
