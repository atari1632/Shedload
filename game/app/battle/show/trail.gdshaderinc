// The way the mech will go. UV.x is how far along it is, in tiles, and UV.y how far across, from
// -1 to 1.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(1.0);
uniform float much = 1.0;

void fragment() {
	float across = abs(UV.y);
	float v = fract(UV.x * 2.2 + across * 0.55 - TIME * 1.5);
	float soft = fwidth(UV.x) * 2.2 + 0.02;
	float arrow = smoothstep(0.42 - soft, 0.42, v) * (1.0 - smoothstep(0.86 - soft, 0.86, v));
	float rim = smoothstep(0.74, 0.74 + fwidth(UV.y) * 1.5, across);
	vec3 paint = to_light(colour);
	vec3 made = mix(paint * 0.62, mix(paint, vec3(1.0), 0.45), arrow);
	ALBEDO = from_light(mix(made, paint * 0.05, rim) * mix(1.0, 1.25, arrow * (1.0 - rim)));
	ALPHA = much * mix(0.94, 0.8, rim);
}
