shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// One tile lighting up.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(1.0);
instance uniform float much = 1.0;

void fragment() {
	vec2 p = abs(UV * 2.0 - 1.0);
	float r = max(p.x, p.y);
	float edge = smoothstep(0.78, 0.94, r) * smoothstep(1.0, 0.96, r);
	ALBEDO = from_light(to_light(colour) * (1.0 + 1.2 * much * edge));
	ALPHA = clamp((0.62 + edge) * smoothstep(1.0, 0.97, r) * much, 0.0, 1.0);
}
