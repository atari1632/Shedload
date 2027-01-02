shader_type spatial;
render_mode depth_draw_never, cull_disabled, shadows_disabled;
// A river going over the edge. UV.x is how far this is from the side of it, and UV.y how far down.
#include "res://app/light.gdshaderinc"

uniform sampler2D ripples : repeat_enable, filter_linear_mipmap;
uniform float deep = 3.5;
uniform vec3 water : source_color = vec3(0.22, 0.44, 0.44);
uniform vec3 foam : source_color = vec3(0.90, 0.95, 0.92);
uniform float glow = 0.0;

varying vec3 place;

void vertex() {
	place = VERTEX;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float s = place.x + place.z;
	float fallen = sqrt(UV.y + 0.04);
	vec4 a = texture(ripples, vec2(s * 0.9, fallen * 0.7 - TIME * 0.55));
	vec4 b = texture(ripples, vec2(s * 1.7 + 0.4, fallen * 0.45 - TIME * 0.4));
	float streaks = a.g * 0.6 + b.r * 0.6;
	float white = (1.0 - 0.6 * min(glow, 1.0)) * smoothstep(0.5, 0.85, streaks + UV.y * 0.1) * smoothstep(0.0, 0.25, UV.y) + smoothstep(0.1, 0.0, UV.x) * 0.5;
	vec3 froth = to_light(foam);
	vec3 made = mix(to_light(water), froth, clamp(white, 0.0, 1.0));
	ALBEDO = from_light(made);
	ROUGHNESS = 0.3;
	// What glows is darker further down, where it has cooled.
	EMISSION = from_light(froth * white * 0.12 + made * glow * smoothstep(3.6, 0.0, UV.y) * 0.7);
	float ragged = smoothstep(0.0, 0.05 + 0.12 * a.r, UV.x - UV.y * 0.02);
	ALPHA = ragged * mix(0.86, 0.55, smoothstep(0.0, 2.0, UV.y)) * smoothstep(deep + 0.9, deep * 0.45, UV.y + streaks * 0.8);
}
