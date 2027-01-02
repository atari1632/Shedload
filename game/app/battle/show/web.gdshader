shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
// A web over one tile: threads out from the middle, and rings that hang between them.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.92, 0.93, 0.95);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float turn = atan(p.y, p.x) / TAU * 9.0;
	float between = abs(fract(turn) - 0.5) * 2.0;
	float soft = fwidth(r) * 1.5 + 0.004;
	// The threads are as wide near the middle as at the edge.
	float off = (1.0 - between) * r * 0.35;
	float thread = smoothstep(0.022 + soft, 0.022, off);
	float hung = r * (1.0 + 0.16 * (1.0 - between)) * 5.5 + sin(floor(turn) * 3.1) * 0.12;
	float ring = smoothstep(0.1 + soft * 5.5, 0.1, abs(fract(hung) - 0.5));
	float body = smoothstep(1.02, 0.9, r + 0.1 * (1.0 - between));
	ALBEDO = colour;
	EMISSION = from_light(to_light(colour) * 0.18);
	ROUGHNESS = 0.6;
	ALPHA = body * clamp(0.16 + thread * 0.8 + ring * 0.7, 0.0, 0.92);
}
