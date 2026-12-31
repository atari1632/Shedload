shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Beams, tracers and rings: things made of light.

uniform vec3 colour : source_color = vec3(1.0);
uniform float boost = 1.9;
instance uniform float much = 1.0;

void fragment() {
	float facing = abs(dot(normalize(NORMAL), VIEW));
	vec3 hot = mix(colour, vec3(1.0), pow(facing, 5.0) * 0.45);
	ALBEDO = hot * boost * much;
	ALPHA = pow(facing, 0.7) * much;
}
