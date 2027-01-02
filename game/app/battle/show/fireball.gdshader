shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_opaque, cull_back, shadows_disabled;
// A ball of fire that burns out into smoke, as `age` goes from 0 to 1.
#include "res://app/light.gdshaderinc"

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform vec3 colour : source_color = vec3(1.0, 0.45, 0.1);
instance uniform float age = 0.0;
instance uniform float luck = 0.0;
varying vec3 on;

float lumps(vec3 p) {
	vec3 w = pow(abs(normalize(on)), vec3(3.0));
	w /= w.x + w.y + w.z;
	return texture(grain, p.yz).r * w.x + texture(grain, p.xz).r * w.y + texture(grain, p.xy).r * w.z;
}

void vertex() {
	on = VERTEX;
	float bulge = textureLod(grain, VERTEX.xy * 0.35 + VERTEX.z * 0.2 + luck, 1.0).r;
	VERTEX *= 0.72 + bulge * 0.62;
}

void fragment() {
	float n = lumps(on * 0.32 + vec3(luck, luck * 1.7 - age * 0.12, luck * 0.6)) * 0.6 + lumps(on * 0.75 + vec3(luck * 2.0, -age * 0.3, 0.0)) * 0.4;
	float heat = clamp(1.25 - age * 1.9 + (n - 0.5) * 1.3, 0.0, 1.0);
	float rim = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 soot = vec3(0.05, 0.045, 0.04) + 0.10 * n;
	vec3 made = mix(soot, to_light(colour) * 1.6, smoothstep(0.12, 0.45, heat));
	made = mix(made, vec3(1.0, 0.78, 0.32) * 2.6, smoothstep(0.42, 0.75, heat));
	made = mix(made, vec3(1.0, 0.95, 0.8) * 4.0, smoothstep(0.75, 1.0, heat));
	ALBEDO = from_light(made);
	ALPHA = smoothstep(0.0, 0.16, n + 0.42 - age * 1.05 - (1.0 - rim) * 0.25);
}
