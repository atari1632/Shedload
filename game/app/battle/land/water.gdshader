shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
// Rivers and floods. It's clearer where it's shallow, and foams along its edges.
#include "res://app/battle/land/marks.gdshaderinc"

uniform sampler2D ripples : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D under_it : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 shallow : source_color = vec3(0.30, 0.52, 0.48);
uniform vec3 deep : source_color = vec3(0.05, 0.17, 0.20);
uniform vec3 foam : source_color = vec3(0.86, 0.92, 0.86);
// How soon it can't be seen through, and how much light it gives. What glows is thick, and has a crust.
uniform float murk = 11.0;
uniform float glow = 0.0;
// How small its waves are. The world map is seen from further up.
uniform float small = 1.0;

varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 tile = place.xz;
	vec2 p = tile * small;
	float z = texture(under_it, SCREEN_UV).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// In a browser, depth goes from -1 to 1.
	z = z * 2.0 - 1.0;
#endif
	vec4 there = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	there.xyz /= there.w;
	vec3 bottom = (INV_VIEW_MATRIX * vec4(there.xyz, 1.0)).xyz;
	float down = clamp(place.y - bottom.y, 0.0, 1.0);

	vec4 a = texture(ripples, p * 0.34 + vec2(TIME * 0.021, TIME * 0.043));
	vec4 b = texture(ripples, p * 0.71 + vec2(-TIME * 0.035, TIME * 0.026));
	vec2 lean = (a.rg - 0.5) * 1.0 + (b.ba - 0.5) * 0.8;
	vec3 n = normalize(vec3(-lean.x * 0.42, 1.0, -lean.y * 0.42));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	float much = 1.0 - exp(-down * murk);
	vec3 near = to_light(shallow);
	vec3 far = to_light(deep);
	vec3 froth = to_light(foam);
	vec3 made = mix(near, far, smoothstep(0.03, 0.3, down));
	float waves = sin(down * 95.0 - TIME * 1.6 + a.r * 7.0) * 0.5 + 0.5;
	float edge = smoothstep(0.055, 0.0, down) * (0.35 + 0.65 * smoothstep(0.35, 0.75, waves + b.g * 0.4));
	float crest = smoothstep(0.74, 0.86, a.g * 0.55 + b.r * 0.55) * 0.18;
	made = mix(made, froth, clamp(edge * 0.8 + crest, 0.0, 1.0));
	float thick = smoothstep(0.1, 0.4, glow);
	if (thick > 0.0) {
		vec4 c = texture(ripples, p * 0.13 + vec2(TIME * 0.006, -TIME * 0.009) + lean * 0.05);
		float bright = smoothstep(0.42, 0.7, c.g * 0.75 + a.r * 0.25);
		made = mix(made, mix(mix(far, near, bright), froth, smoothstep(0.66, 0.9, bright * c.b * 1.3) * 0.6), thick);
	}

	vec4 over = marks(tile + lean * 0.02, TIME);
	ALBEDO = from_light(mix(made, over.rgb * 0.8, over.a * 0.8));
	EMISSION = from_light(over.rgb * over.a * over.a * 0.5 + made * glow * (1.0 - over.a * 0.7));
	ROUGHNESS = mix(0.07 + thick * 0.35, 0.6, clamp(edge + over.a * 0.6, 0.0, 1.0));
	SPECULAR = 0.6;
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALPHA = clamp(max(much * (0.86 + 0.14 * thick) + 0.12 + rim * 0.3, over.a * 0.9), 0.0, 1.0) * smoothstep(0.0, 0.006, down);
}
