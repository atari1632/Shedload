shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// A pillar of light that thins out towards the top.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(1.0);

void fragment() {
	float up = clamp(UV.y * 2.0, 0.0, 1.0);
	float edge = pow(abs(dot(normalize(NORMAL), VIEW)), 0.8);
	ALBEDO = from_light_on_top(to_light(colour) * up * up * 0.42 * edge * (0.85 + 0.15 * sin(TIME * 2.0)));
	ALPHA = 1.0;
}
