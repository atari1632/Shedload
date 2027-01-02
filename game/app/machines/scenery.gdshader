shader_type spatial;
render_mode cull_disabled;
// Trees, ruins and whatever else stands about. Leaves stir in the wind, and whatever is in the
// way of the view turns see-through.
#include "res://app/machines/surface.gdshaderinc"

uniform float leafy = 0.0;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform float fade = 1.0;
#else
instance uniform float fade = 1.0;
#endif
varying float far_off;

void vertex() {
	spot = VERTEX;
	out_of = NORMAL;
	vec3 there = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (leafy > 0.0) {
		float gust = sin(TIME * 1.1 + there.x * 0.7 + there.z * 0.5) * 0.6 + sin(TIME * 2.7 + there.x * 3.1 + there.y * 2.0) * 0.4;
		VERTEX += vec3(gust, gust * 0.3, -gust * 0.7) * 0.018 * leafy * clamp(VERTEX.y * 1.4, 0.0, 1.6);
	}
	far_off = length((VIEW_MATRIX * vec4(there, 1.0)).xyz);
}

void fragment() {
	// The view is `CAMERA_POSITION_WORLD` high up, so anything this near it is in the way.
	float seen = min(fade, smoothstep(2.2, 4.2, far_off));
	if (seen < 0.995) {
		float dots = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
		if (dots > seen) {
			discard;
		}
	}
	vec4 g = grain_at(1.3);
	vec4 fine = grain_at(4.0);
	float open = COLOR.r;
	float edge = smoothstep(0.62 - wear * 0.34, 0.72 - wear * 0.34, fine.g * 0.65 + g.r * 0.35) * COLOR.g * step(0.01, wear);
	vec3 paint = to_light(colour);
	vec3 made = mix(paint * (0.86 + COLOR.b * 0.28) * (0.84 + g.g * 0.32), to_light(under) * (0.85 + g.g * 0.3), clamp(edge, 0.0, 1.0));
	float dirt = clamp(smoothstep(0.42, 0.9, g.b * 0.6 + g.r * 0.4) * 0.5 + (1.0 - open) * 0.7, 0.0, 1.0) * grime;
	made = mix(made, vec3(0.05, 0.048, 0.028), dirt * 0.6);
	ALBEDO = from_light(made * mix(mix(0.35, 0.55, leafy), 1.0, open));
	METALLIC = metal * (1.0 - dirt);
	ROUGHNESS = clamp(rough + (fine.g - 0.5) * 0.15, 0.05, 1.0);
	SPECULAR = mix(0.5, 0.25, leafy);
	AO = open;
	AO_LIGHT_AFFECT = 0.3;
	EMISSION = from_light(paint * glow);
	if (leafy > 0.0) {
		// Leaves let the sun through, and are lit the same from both sides.
		BACKLIGHT = paint * vec3(0.75, 0.8, 0.3) * leafy;
		if (!FRONT_FACING) {
			NORMAL = -NORMAL;
		}
	}
}
