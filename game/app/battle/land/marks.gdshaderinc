// What the battle screen marks on the tiles, drawn into the ground and the water themselves so
// that it follows every slope. `marked` has one dot for each tile, with a bit for each mark: eight
// in red, and the rest in green.
#include "res://app/light.gdshaderinc"

uniform sampler2D marked : filter_nearest, repeat_disable;
uniform vec2 map_size = vec2(1.0);
uniform vec3 guard : source_color;
uniform vec3 harm : source_color;
uniform vec3 hazard : source_color;
uniform vec3 lamp : source_color;
uniform vec3 bone : source_color;
uniform vec3 mend : source_color;
uniform vec3 storm_tint : source_color = vec3(0.5);

const int REACH = 1;
const int DANGER = 2;
const int PICKED = 4;
const int AIMS = 8;
const int COVERED = 16;
const int PATH = 32;
const int HOVER = 64;
const int FAR_EDGE = 128;
const int SAFE = 256;
const int CLOUD = 512;
const int COMING = 1024;

int marks_on(ivec2 c) {
	if (c.x < 0 || c.y < 0 || c.x >= int(map_size.x) || c.y >= int(map_size.y)) {
		return 0;
	}
	vec2 dot_here = texelFetch(marked, c, 0).rg * 255.0 + 0.5;
	return int(dot_here.r) + int(dot_here.g) * 256;
}

// How far inside an area this is, from the nearest side where it stops.
float inside(int bit, vec2 f, int e, int s, int w, int n, ivec4 corners) {
	float d = 1.0;
	bool to_e = (e & bit) == 0;
	bool to_s = (s & bit) == 0;
	bool to_w = (w & bit) == 0;
	bool to_n = (n & bit) == 0;
	if (to_e) { d = min(d, 1.0 - f.x); }
	if (to_s) { d = min(d, 1.0 - f.y); }
	if (to_w) { d = min(d, f.x); }
	if (to_n) { d = min(d, f.y); }
	if (!to_e && !to_s && (corners.x & bit) == 0) { d = min(d, length(vec2(1.0) - f)); }
	if (!to_w && !to_s && (corners.y & bit) == 0) { d = min(d, length(vec2(f.x, 1.0 - f.y))); }
	if (!to_w && !to_n && (corners.z & bit) == 0) { d = min(d, length(f)); }
	if (!to_e && !to_n && (corners.w & bit) == 0) { d = min(d, length(vec2(1.0 - f.x, f.y))); }
	return d;
}

void lay_over(inout vec4 under_it, vec3 colour, float much) {
	under_it.rgb = mix(under_it.rgb, colour, much / max(much + under_it.a * (1.0 - much), 0.0001));
	under_it.a = much + under_it.a * (1.0 - much);
}

// The colour of all the marks at a place on the map, and how much they cover.
vec4 marks(vec2 p, float time) {
	vec4 all = vec4(0.0);
	ivec2 c = ivec2(floor(p));
	if (c.x < 0 || c.y < 0 || c.x >= int(map_size.x) || c.y >= int(map_size.y)) {
		return all;
	}
	vec2 f = fract(p);
	float soft = max(fwidth(p.x) + fwidth(p.y), 0.002) * 0.7;
	float side = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	// The edges between tiles, just enough to count them.
	lay_over(all, vec3(0.03, 0.04, 0.01), (1.0 - smoothstep(0.008, 0.008 + soft, side)) * 0.2);
	int me = marks_on(c);
	if (me == 0) {
		return all;
	}
	int e = marks_on(c + ivec2(1, 0));
	int s = marks_on(c + ivec2(0, 1));
	int w = marks_on(c + ivec2(-1, 0));
	int n = marks_on(c + ivec2(0, -1));
	ivec4 corners = ivec4(marks_on(c + ivec2(1, 1)), marks_on(c + ivec2(-1, 1)), marks_on(c + ivec2(-1, -1)), marks_on(c + ivec2(1, -1)));

	if ((me & FAR_EDGE) != 0) {
		// Arrows that run off the edge.
		float v = fract(f.x - abs(f.y - 0.5) * -0.7 - time * 0.45);
		lay_over(all, to_light(mend), 0.16 + 0.44 * smoothstep(0.55, 0.62, v) * smoothstep(1.0, 0.93, v));
	}
	if ((me & CLOUD) != 0) {
		// Where the storm is, with a solid line down its front.
		lay_over(all, to_light(storm_tint) * 0.4, 0.4);
		if ((e & CLOUD) == 0) {
			lay_over(all, to_light(storm_tint), 0.95 * smoothstep(0.9 - soft, 0.9, f.x));
		}
	}
	if ((me & COMING) != 0) {
		// Where it gets to next turn: dots, and a broken line.
		float spot = 1.0 - smoothstep(0.17, 0.17 + soft * 3.0, length(fract(p * 3.0) - 0.5));
		lay_over(all, to_light(storm_tint), 0.1 + 0.55 * spot);
		if ((e & (CLOUD | COMING)) == 0) {
			lay_over(all, to_light(storm_tint), 0.95 * step(0.4, fract(p.y * 3.0)) * smoothstep(0.88 - soft, 0.88, f.x));
		}
	}
	if ((me & SAFE) != 0) {
		// A plus in the middle, and an edge round all of them.
		float d = inside(SAFE, f, e, s, w, n, corners);
		vec2 arm = abs(f - 0.5);
		float plus = (1.0 - smoothstep(0.035, 0.035 + soft, min(arm.x, arm.y))) * (1.0 - smoothstep(0.13, 0.13 + soft, max(arm.x, arm.y)));
		lay_over(all, to_light(mend), 0.14 + 0.75 * plus);
		lay_over(all, to_light(mend), 0.85 * (1.0 - smoothstep(0.045, 0.045 + soft, d)));
	}
	if ((me & REACH) != 0) {
		float d = inside(REACH, f, e, s, w, n, corners);
		lay_over(all, to_light(guard), 0.13 + 0.3 * exp(-d * 9.0));
		lay_over(all, to_light(guard), (1.0 - smoothstep(0.012, 0.012 + soft, side)) * 0.3);
		lay_over(all, mix(to_light(guard), vec3(1.0), 0.35), 0.95 * (1.0 - smoothstep(0.035, 0.035 + soft, d)));
	}
	if ((me & DANGER) != 0) {
		bool picked = (me & PICKED) != 0;
		float v = abs(fract((p.x + p.y) * 2.5 - time * 0.22) - 0.5) * 2.0;
		float wide = 5.0 * soft;
		float stripe = smoothstep(0.5 - wide, 0.5 + wide, v);
		float d = inside(DANGER, f, e, s, w, n, corners);
		lay_over(all, to_light(harm) * 0.35, 0.3);
		lay_over(all, to_light(harm), stripe * (picked ? 0.95 : 0.7));
		lay_over(all, to_light(harm), 0.9 * (1.0 - smoothstep(0.04, 0.04 + soft, d)));
	}
	if ((me & PICKED) != 0) {
		float d = inside(PICKED, f, e, s, w, n, corners);
		lay_over(all, mix(to_light(harm), vec3(1.0), 0.45), 1.0 - smoothstep(0.055, 0.055 + soft, d));
	}
	if ((me & AIMS) != 0) {
		float d = inside(AIMS, f, e, s, w, n, corners);
		lay_over(all, to_light(hazard), 0.16 + 0.25 * exp(-d * 9.0));
		lay_over(all, to_light(hazard), 0.9 * (1.0 - smoothstep(0.03, 0.03 + soft, d)));
	}
	if ((me & COVERED) != 0) {
		float d = inside(COVERED, f, e, s, w, n, corners);
		lay_over(all, to_light(hazard), 0.42 + 0.1 * sin(time * 5.0));
		lay_over(all, to_light(lamp), 1.0 - smoothstep(0.06, 0.06 + soft, d));
	}
	if ((me & PATH) != 0) {
		// `Trail` draws the way itself. These are the tiles it goes over.
		lay_over(all, to_light(bone), 0.26 + 0.5 * (1.0 - smoothstep(0.03, 0.03 + soft, side)));
	}
	if ((me & HOVER) != 0) {
		vec2 out_there = abs(f - 0.5);
		float far = max(out_there.x, out_there.y);
		float near = min(out_there.x, out_there.y);
		float frame = smoothstep(0.415 - soft, 0.415, far) * (1.0 - smoothstep(0.475, 0.475 + soft, far));
		lay_over(all, to_light(bone), frame * smoothstep(0.24 - soft, 0.24, near));
	}
	return all;
}
