shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// Whatever drifts about in the air. Each speck goes its own way, and one that leaves the box round
// the viewer comes back in at the other side. It all happens here, so it costs next to nothing.
#include "res://app/light.gdshaderinc"

uniform vec3 middle = vec3(0.0);
uniform vec3 box = vec3(22.0, 7.0, 18.0);
uniform vec3 goes = vec3(0.0, -1.0, 0.0);
uniform float sways = 0.0;
// How wide and how long a speck is, in tiles. A long one points the way it goes.
uniform vec2 size = vec2(0.03, 0.03);
uniform vec4 first : source_color = vec4(1.0);
uniform vec4 other : source_color = vec4(1.0);
uniform float boost = 1.0;

varying vec4 shade;

void vertex() {
	vec4 luck = INSTANCE_CUSTOM;
	float pace = 0.7 + luck.w * 0.6;
	vec3 at = luck.xyz * box + goes * pace * TIME + vec3(sin(TIME * pace + luck.x * 40.0), 0.0, cos(TIME * pace * 0.8 + luck.z * 40.0)) * sways;
	vec3 low = middle - box * vec3(0.5, 0.12, 0.5);
	at = low + mod(at - low, box);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - at);
	vec3 along = size.y > size.x * 1.5 ? normalize(goes) : normalize(cross(eye, vec3(1.0, 0.0, 0.3)));
	vec3 side = normalize(cross(along, eye));
	VERTEX = at + side * VERTEX.x * size.x + along * VERTEX.y * size.y;
	// Specks at the edge of the box fade, so that none of them comes from nowhere.
	vec3 edge = min(at - low, low + box - at) / box;
	shade = mix(first, other, step(0.5, fract(luck.w * 7.0)));
	shade.rgb = to_light(shade.rgb);
	shade.a *= smoothstep(0.0, 0.08, min(min(edge.x, edge.z), edge.y));
}

void fragment() {
	ALBEDO = from_light(shade.rgb * boost);
	ALPHA = shade.a * smoothstep(0.5, 0.3, length(UV - 0.5));
}
