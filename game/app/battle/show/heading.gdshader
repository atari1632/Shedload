shader_type spatial;
render_mode depth_draw_always, shadows_disabled;
// The ghost's arrow: painted like the machine, and drawn over everything.
#define ON_TOP
#include "res://app/machines/surface.gdshaderinc"
#include "res://app/machines/paintwork.gdshaderinc"

void vertex() {
	spot = VERTEX;
	out_of = NORMAL;
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	// Pulled to the near end of the depth range, where 1 is nearest, so that nothing is in front
	// of it and its own parts are still in order.
	POSITION.z += POSITION.w * 0.5;
}
