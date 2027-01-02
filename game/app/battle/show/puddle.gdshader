shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;
// Something spilt on a tile: oil, acid, or the black that a fire leaves.
#include "res://app/light.gdshaderinc"

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform vec3 colour : source_color = vec3(0.02);
uniform float glow = 0.0;
uniform float rough = 0.06;
uniform float bubbles = 0.0;
varying vec2 there;

void vertex() {
	there = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float torn = texture(grain, there * 0.23 + 0.11).r * 0.65 + texture(grain, there * 0.7).r * 0.35;
	float much = length(p * (1.0 + 0.12 * p.yx * p.yx)) + (torn - 0.5) * 0.85;
	float body = smoothstep(0.86, 0.78, much);
	float lip = body * smoothstep(0.55, 0.8, much);
	vec2 b = there * 9.0;
	vec2 cell = floor(b);
	float luck = fract(sin(dot(cell, vec2(12.98, 78.23))) * 43758.5);
	float t = fract(TIME * (0.4 + luck * 0.5) + luck * 7.0);
	float r = length(fract(b) - 0.5 - (vec2(luck, fract(luck * 9.7)) - 0.5) * 0.4);
	float bubble = bubbles * smoothstep(0.05, 0.0, abs(r - t * 0.28)) * (1.0 - t) * step(0.35, luck);
	vec3 paint = to_light(colour);
	ALBEDO = from_light(mix(paint * (0.75 + 0.5 * torn), vec3(1.0), clamp(lip * 0.12 + bubble * 0.6, 0.0, 1.0)));
	EMISSION = from_light(paint * glow * (0.5 + 0.5 * torn + lip + bubble * 2.0));
	ROUGHNESS = rough;
	SPECULAR = mix(0.7, 0.05, rough);
	ALPHA = body * 0.93;
}
