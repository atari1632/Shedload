shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// Tufts of grass. They take their colour from the ground they grow in, so that they belong to it.
#include "res://app/light.gdshaderinc"

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 green : source_color = vec3(0.24, 0.36, 0.12);
uniform vec3 green_dry : source_color = vec3(0.38, 0.41, 0.16);
uniform vec3 green_high : source_color = vec3(0.37, 0.50, 0.17);

varying vec3 turf;
varying float up;

void vertex() {
	vec3 there = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 p = there.xz;
	float broad = textureLod(grain, p * 0.061, 2.0).r * 0.7 + textureLod(grain, p * 0.31, 2.0).r * 0.3;
	turf = mix(mix(to_light(green), to_light(green_dry), smoothstep(0.42, 0.78, broad)), to_light(green_high), smoothstep(0.2, 0.35, there.y) * 0.6);
	turf *= 0.85 + fract(sin(dot(p, vec2(12.9, 78.2))) * 43758.5) * 0.3;
	up = clamp(VERTEX.y * 7.0, 0.0, 1.0);
	float gust = sin(TIME * 1.3 + there.x * 0.7 + there.z * 0.5) * 0.7 + sin(TIME * 3.1 + there.x * 2.3 + there.z * 1.7) * 0.3;
	VERTEX.xz += vec2(gust, -gust * 0.6) * 0.03 * up * up;
	// Lit as the ground is, or each blade would stand out.
	NORMAL = normalize(mix(NORMAL, vec3(0.0, 1.0, 0.0), 0.8));
}

void fragment() {
	ALBEDO = from_light(turf * mix(0.5, 1.25, up));
	ROUGHNESS = 0.9;
	SPECULAR = 0.15;
	BACKLIGHT = turf * 0.45 * up;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
