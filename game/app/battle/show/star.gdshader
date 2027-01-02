shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// A flash with rays, which always faces the viewer.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(1.0);

void vertex() {
	float size = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float ray = pow(abs(cos(atan(p.y, p.x) * 2.5 + 0.6)), 5.0);
	float r = length(p) / (0.35 + 0.65 * ray);
	float much = smoothstep(1.0, 0.0, r);
	ALBEDO = from_light_on_top(mix(to_light(colour), vec3(1.0), much * 0.8) * 5.0);
	ALPHA = much * much;
}
