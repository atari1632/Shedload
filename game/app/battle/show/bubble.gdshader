shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled;
// A shield dome.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.56, 0.77, 0.81);
varying vec3 on;

void vertex() {
	on = VERTEX;
}

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.2);
	vec2 g = vec2(atan(on.z, on.x) * 5.0, on.y * 7.0);
	g.x += step(0.5, fract(g.y * 0.5)) * 0.5;
	vec2 f = abs(fract(g) - 0.5);
	float net = smoothstep(0.42, 0.49, max(f.x, f.y));
	float sweep = pow(0.5 + 0.5 * sin(on.y * 5.0 - TIME * 2.5), 8.0);
	ALBEDO = from_light_on_top(to_light(colour) * (0.05 + rim * 1.1 + net * (0.05 + 0.25 * sweep + rim * 0.3)));
	ALPHA = 1.0;
}
