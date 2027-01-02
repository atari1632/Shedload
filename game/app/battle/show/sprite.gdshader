shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// One soft puff that always faces the viewer: smoke, dust, sparks and flames are made of these.
#include "res://app/light.gdshaderinc"

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform float boost = 1.0;      // Over 1, it glows.
uniform float lumpy = 0.6;      // How much of it is torn away.

uniform float tall = 1.0;       // A flame is taller than it's wide, and pointed.
varying float turned;

void vertex() {
	mat4 there = mat4(normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	float a = INSTANCE_CUSTOM.x;
	there = there * mat4(vec4(cos(a), -sin(a), 0.0, 0.0), vec4(sin(a), cos(a), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	vec3 size = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	MODELVIEW_MATRIX = VIEW_MATRIX * there * mat4(vec4(size.x, 0.0, 0.0, 0.0), vec4(0.0, size.y * tall, 0.0, 0.0), vec4(0.0, 0.0, size.z, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	turned = fract(dot(MODEL_MATRIX[3].xz, vec2(3.17, 1.73)) * 0.05 + a * 0.13);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (tall > 1.0) {
		// Narrow at the top, and licking upwards.
		float up = 0.5 - p.y * 0.5;
		p.x = p.x / mix(1.0, 0.28, up) + (texture(grain, vec2(turned, UV.y * 0.4 + TIME * 0.7)).r - 0.5) * 1.6 * up;
	}
	float r = length(p);
	float torn = texture(grain, UV * 0.33 + vec2(turned, turned * 1.7)).r;
	float much = smoothstep(1.0, 0.25, r) * mix(1.0, smoothstep(0.25, 0.7, torn + (1.0 - r) * 0.35), lumpy);
	// The colours of puffs count as light as they are.
	ALBEDO = from_light(COLOR.rgb * boost * (0.8 + 0.4 * (0.5 - p.y * 0.5) * step(boost, 1.01) + 0.0));
	ALPHA = clamp(COLOR.a * much, 0.0, 1.0);
}
