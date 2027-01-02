shader_type spatial;
// The land. `tiles` has one dot for each tile: what kind of ground it is in red, and how high in
// green. The kinds run into each other along ragged edges, and anything steep is bare earth.
#include "res://app/battle/land/marks.gdshaderinc"

uniform sampler2D tiles : filter_nearest, repeat_disable;
// Where the first dot of `tiles` is on the map.
uniform vec2 corner = vec2(0.0);
uniform sampler2D grass : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D road : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D mud : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cliff : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 green : source_color = vec3(0.24, 0.36, 0.12);
uniform vec3 green_dry : source_color = vec3(0.38, 0.41, 0.16);
uniform vec3 green_high : source_color = vec3(0.37, 0.50, 0.17);
uniform vec3 asphalt : source_color = vec3(0.45, 0.43, 0.39);
uniform vec3 dirt : source_color = vec3(0.33, 0.24, 0.15);
uniform vec3 silt : source_color = vec3(0.30, 0.29, 0.19);
uniform vec3 earth : source_color = vec3(0.40, 0.28, 0.17);
// The upper parts of a ledge, and how much moss there is at its foot.
uniform vec3 earth_high : source_color = vec3(0.36, 0.33, 0.28);
uniform float moss = 0.7;
// How ragged the edges are where two kinds meet, and how much of a second, larger grass is mixed in.
uniform float ragged = 1.0;
uniform float second = 0.4;
// How wet the mud is, and what glows in the cracks of it.
uniform float wet_mud = 0.9;
uniform vec3 ember : source_color = vec3(0.0);

varying vec3 place;
varying vec3 slope;

vec2 tile_at(ivec2 c) {
	return texelFetch(tiles, clamp(c - ivec2(corner), ivec2(0), textureSize(tiles, 0) - 1), 0).rg * 255.0;
}

void vertex() {
	place = VERTEX;
	slope = NORMAL;
}

void fragment() {
	vec2 p = place.xz;
	vec4 broad = texture(grain, p * 0.061);
	vec4 close = texture(grain, p * 0.31);

	// Which kinds meet here.
	vec2 bent = p + ((close.rg - 0.5) * 0.6 + (broad.gr - 0.5) * 0.3) * ragged;
	vec2 u = bent - 0.5;
	ivec2 i = ivec2(floor(u));
	vec2 f = smoothstep(mix(0.46, 0.18, ragged), mix(0.54, 0.82, ragged), u - vec2(i));
	float has_grass = 0.0;
	float has_road = 0.0;
	float has_mud = 0.0;
	float has_bed = 0.0;
	float lush = 0.0;
	float ups = 0.0;
	for (int k = 0; k < 4; k++) {
		ivec2 o = ivec2(k & 1, k >> 1);
		vec2 t = tile_at(i + o);
		float w = mix(1.0 - f.x, f.x, float(o.x)) * mix(1.0 - f.y, f.y, float(o.y));
		int kind = int(t.x + 0.5);
		if (kind == 0) { has_grass += w; }
		else if (kind == 1) { has_road += w; }
		else if (kind == 2) { has_mud += w; }
		else { has_bed += w; }
		ups += w * step(0.5, t.y);
	}
	lush = ups;

	vec4 g = texture(grass, p * 0.5);
	vec4 g2 = texture(grass, p.yx * 0.23 + 0.3);
	// Most of the land is only grass, so the others are read only where they are.
	vec2 px = dFdx(p);
	vec2 py = dFdy(p);
	vec4 r = vec4(0.0);
	vec4 m = vec4(0.0);
	if (has_road > 0.0) {
		r = textureGrad(road, p * 0.5, px * 0.5, py * 0.5);
	}
	if (has_mud + has_bed > 0.0) {
		m = textureGrad(mud, p * 0.45, px * 0.45, py * 0.45);
	}

	// The higher of two textures shows first, so that grass grows into the cracks of a road.
	float a = has_grass * 1.25 + g.g * 0.35 * step(0.01, has_grass);
	float b = has_road + r.g * 0.4 * step(0.01, has_road);
	float c = has_mud + m.g * 0.4 * step(0.01, has_mud);
	float d = has_bed + m.r * 0.3 * step(0.01, has_bed);
	float most = max(max(a, b), max(c, d)) - 0.22;
	a = max(a - most, 0.0);
	b = max(b - most, 0.0);
	c = max(c - most, 0.0);
	d = max(d - most, 0.0);
	float whole = a + b + c + d;
	a /= whole;
	b /= whole;
	c /= whole;
	d /= whole;

	vec3 turf = mix(to_light(green), to_light(green_dry), smoothstep(0.42, 0.78, broad.r * 0.7 + close.r * 0.3));
	turf = mix(turf, to_light(green_high), lush * 0.6);
	turf *= 0.42 + 0.72 * mix(g.r, g2.r, second) + (close.g - 0.5) * 0.12;
	vec3 tar = to_light(asphalt) * (0.35 + 0.8 * r.r) * (0.9 + broad.g * 0.2);
	vec3 muck = to_light(dirt) * (0.35 + 0.95 * m.r);
	vec3 bed = to_light(silt) * (0.4 + 0.7 * m.r);
	vec3 made = turf * a + tar * b + muck * c + bed * d;
	float bump = mix(g.g, g2.g, second * 0.625) * 0.045 * a + r.g * 0.022 * b + m.g * 0.05 * c + m.g * 0.03 * d;
	float rough = mix(0.95, 0.75, g.b) * a + mix(0.9, 0.62, r.b) * b + mix(0.96 - 0.6 * wet_mud, 0.9, m.b) * c + 0.6 * d;

	// Bare earth where it's steep, with the grass hanging over.
	float steep = smoothstep(0.86, 0.70, slope.y + (close.r - 0.5) * 0.25 + (g.g - 0.5) * 0.2);
	if (steep > 0.0) {
		vec4 ca = texture(cliff, vec2(place.x, -place.y * 1.15) * 0.62);
		vec4 cb = texture(cliff, vec2(place.z, -place.y * 1.15) * 0.62);
		float side = smoothstep(0.35, 0.65, abs(slope.x) / max(abs(slope.x) + abs(slope.z), 0.001));
		vec4 k = mix(ca, cb, side);
		vec3 bare = mix(to_light(earth), to_light(earth_high), smoothstep(0.45, 0.8, broad.g)) * (0.30 + 0.75 * k.r);
		// Darker towards the foot, so that a ledge stands out from the grass below it.
		bare *= mix(0.55, 1.1, smoothstep(0.0, 0.4, place.y));
		// Damp and mossy lower down.
		bare = mix(bare, to_light(green) * 0.5, smoothstep(0.26, 0.02, place.y) * smoothstep(0.35, 0.7, close.g) * moss);
		made = mix(made, bare, steep);
		bump = mix(bump, k.g * 0.09, steep);
		rough = mix(rough, 0.9, steep);
	}

	// Shade at the foot of a ledge.
	float up_here = clamp(place.y / 0.5, 0.0, 1.0);
	float shut = clamp(ups - up_here, 0.0, 1.0);
	made *= 1.0 - 0.6 * shut;

	// It's dark at the bottom of a gap.
	made *= mix(0.10, 1.0, smoothstep(-2.1, -0.45, place.y));

	// Wet by the water, and dark under it.
	float wet = smoothstep(0.02, -0.11, place.y) * step(place.y, 0.05);
	made *= mix(1.0, 0.5, wet);
	rough = mix(rough, 0.25, wet * 0.8);

	// The normal from the bump, by how it changes from one pixel to the next.
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 nn = normalize(NORMAL);
	vec3 rx = cross(dy, nn);
	vec3 ry = cross(nn, dx);
	float det = dot(dx, rx);
	vec3 pull = sign(det) * (dFdx(bump) * rx + dFdy(bump) * ry);
	NORMAL = normalize(abs(det) * nn - pull * 0.9);

	ROUGHNESS = rough;
	SPECULAR = 0.35;
	AO = 1.0 - 0.35 * shut;
	// Embers come and go in the cracks.
	float lit = c * (1.0 - steep) * smoothstep(0.42, 0.08, m.g) * (0.55 + 0.45 * sin(TIME * 0.9 + broad.r * 24.0 + p.x));
	vec3 hot = to_light(ember) * lit * 2.2;

	if (slope.y > 0.55) {
		vec4 over = marks(p, TIME);
		// The lines bend with the lie of the grass a little.
		made = mix(made, over.rgb * 0.8, over.a * 0.9);
		hot = mix(hot, over.rgb * over.a * 0.55, over.a);
		ROUGHNESS = mix(ROUGHNESS, 0.8, over.a);
	}
	ALBEDO = from_light(made);
	EMISSION = from_light(hot);
}
