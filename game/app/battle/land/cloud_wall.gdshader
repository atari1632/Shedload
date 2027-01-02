shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// The bank of cloud that `CloudWall` is made of. Each puff has its own place behind the front,
// rolls about it and drifts across the strip. It all happens here, so it costs next to nothing.
#include "res://app/light.gdshaderinc"

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform float front = 0.0;		// Where its front is, in tiles from the near end of the strip.
uniform float span = 10.0;		// How far back from that it goes.
uniform float deep = 9.0;		// How wide the strip is.
uniform float tall = 2.4;
uniform vec4 first : source_color = vec4(1.0);
uniform vec4 other : source_color = vec4(1.0);
uniform vec3 clear_at = vec3(-100.0);	// What has to be seen through it.
uniform float lively = 1.0;
uniform float flash = 0.0;

varying vec4 shade;
varying float turned;
varying float high_up;

void vertex() {
	vec4 luck = INSTANCE_CUSTOM;
	float t = TIME * lively;
	// Thickest at the front.
	float back = pow(luck.x, 1.9) * span;
	float size = 1.2 + luck.w * 1.1;
	float wide = deep + 3.0;
	float z = mod(luck.y * wide + t * (0.2 + luck.w * 0.35), wide) - 1.5;
	float roll = t * (0.6 + luck.w) + luck.x * 40.0;
	vec3 at = vec3(front - back - size * 0.32 + sin(roll) * 0.2, 0.15 + luck.z * luck.z * tall + cos(roll * 0.8) * 0.18, z);

	shade = mix(first, other, step(0.5, fract(luck.w * 7.0)));
	shade.rgb = to_light(shade.rgb);
	shade.a *= smoothstep(-1.5, 0.2, z) * smoothstep(deep + 1.5, deep - 0.2, z);
	shade.a *= 1.0 - 0.35 * luck.z;
	shade.a *= 1.0 - 0.6 * smoothstep(span * 0.6, span, back);
	// Thin out whatever is between the viewer and the mech, and what's right on top of it.
	vec3 heart = clear_at + vec3(0.0, 0.8, 0.0);
	vec3 sight = normalize(CAMERA_POSITION_WORLD - heart);
	vec3 from = at - heart;
	float off_line = length(from - sight * max(dot(from, sight), 0.0));
	shade.a *= mix(0.1, 1.0, smoothstep(0.7, 2.4, off_line));
	// Looking out from inside it, it would hide everything.
	vec3 forward = -INV_VIEW_MATRIX[2].xyz;
	shade.a *= mix(1.0, 0.3, smoothstep(-0.2, 0.5, forward.x));
	shade.rgb += flash * step(0.7, luck.w) * 0.8;
	turned = fract(luck.x * 7.31 + luck.y * 3.17);

	VERTEX = at + normalize(INV_VIEW_MATRIX[0].xyz) * VERTEX.x * size + normalize(INV_VIEW_MATRIX[1].xyz) * VERTEX.y * size * 0.85;
	high_up = VERTEX.y;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float torn = texture(grain, UV * 0.33 + vec2(turned, turned * 1.7)).r;
	ALBEDO = from_light(shade.rgb * (0.82 + 0.32 * (1.0 - UV.y)));
	ALPHA = clamp(shade.a * smoothstep(1.0, 0.2, r) * smoothstep(0.2, 0.75, torn + (1.0 - r) * 0.4), 0.0, 1.0);
	// Thinning towards the ground, or the ground would cut every puff off in a straight line.
	ALPHA *= smoothstep(-0.05, 0.55, high_up);
}
