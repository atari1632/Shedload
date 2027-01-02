shader_type spatial;
render_mode depth_prepass_alpha, cull_back;
// Jars and domes.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.8, 0.9, 0.95);
uniform float clear = 0.3;
// Only scenery fades. See `scenery.gdshader`, and `surface.gdshaderinc` for why there are two kinds.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 0.0);
uniform float burnt = 0.0;
uniform float fade = 1.0;
#else
instance uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 0.0);
instance uniform float burnt = 0.0;
instance uniform float fade = 1.0;
#endif

void fragment() {
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	ALBEDO = from_light(mix(to_light(colour), vec3(0.04), burnt * 0.8));
	ALPHA = clamp(clear + rim * 0.55 + burnt * 0.4, 0.0, 1.0) * fade;
	ROUGHNESS = 0.05;
	METALLIC = 0.1;
	vec3 hit = to_light(tint.rgb);
	EMISSION = from_light(hit * tint.a * step(0.5, hit.r));
}
