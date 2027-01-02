shader_type spatial;
render_mode unshaded, depth_prepass_alpha, shadows_disabled;
// Where the mech would end up: a shape made of light.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.56, 0.77, 0.81);

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.6);
	float lines = 0.5 + 0.5 * sin(FRAGCOORD.y * 1.4 - TIME * 5.0);
	ALBEDO = from_light(to_light(colour) * (0.45 + rim * 1.3 + COLOR.g * 0.5));
	ALPHA = clamp(0.3 + rim * 0.5 + lines * 0.08 + COLOR.g * 0.2, 0.0, 0.92);
}
