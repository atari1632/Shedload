shader_type spatial;
// The sides of the slab. UV.x is how far along a side this is, and UV.y how far under the grass.
// In the colours, red is a road overhead, green is how open it is, and blue is a river overhead.
#include "res://app/light.gdshaderinc"

uniform sampler2D cliff : repeat_enable, filter_linear_mipmap;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap;

uniform vec3 turf : source_color = vec3(0.21, 0.30, 0.09);
uniform vec3 topsoil : source_color = vec3(0.21, 0.14, 0.085);
uniform vec3 clay : source_color = vec3(0.50, 0.29, 0.15);
uniform vec3 sand : source_color = vec3(0.64, 0.50, 0.30);
uniform vec3 blue_clay : source_color = vec3(0.36, 0.37, 0.35);
uniform vec3 rock : source_color = vec3(0.27, 0.25, 0.25);
uniform vec3 seam : source_color = vec3(0.12, 0.11, 0.115);
uniform vec3 tar : source_color = vec3(0.16, 0.16, 0.16);
uniform vec3 hardcore : source_color = vec3(0.47, 0.44, 0.38);
// How far the turf hangs over the edge, and how much the dark seam glows.
uniform float hang : hint_range(0.0, 3.0) = 1.0;
uniform float seam_glow = 0.0;

varying vec3 place;

// One layer after another, with a dark line where they meet.
void layer(inout vec3 made, vec3 next, float down, float start, float soft) {
	float in_it = smoothstep(start - soft, start + soft, down);
	made = mix(made, next, in_it) * (1.0 - 0.32 * exp(-abs(down - start) * 26.0));
}

void vertex() {
	place = VERTEX;
}

void fragment() {
	float s = UV.x;
	float under = UV.y;
	vec4 broad = texture(grain, vec2(s * 0.071, place.y * 0.05));
	vec4 k = texture(cliff, vec2(s, -place.y * 1.2) * 0.55);
	vec4 fine = texture(grain, vec2(s, place.y) * 0.55);
	// The layers lie nearly level, whatever the ground on top does.
	float down = -place.y + (broad.r - 0.5) * 0.9 + sin(s * 0.42) * 0.09 + (fine.r - 0.5) * 0.08;

	vec3 made = to_light(topsoil);
	layer(made, to_light(clay), down, 0.52, 0.03);
	layer(made, to_light(sand), down, 1.16, 0.05);
	layer(made, to_light(clay) * vec3(0.8, 0.82, 0.9), down, 1.42, 0.03);
	layer(made, to_light(blue_clay), down, 1.95, 0.03);
	layer(made, to_light(seam), down, 2.42, 0.02);
	layer(made, to_light(rock), down, 2.56, 0.02);
	layer(made, to_light(rock) * 1.25, down, 3.02, 0.02);
	// Rock and hard clay are cracked. The earth above them is only lumpy.
	float hard = smoothstep(1.7, 2.1, down);
	vec4 lumps = texture(grain, vec2(s * 0.9, place.y * 1.5) * 1.3);
	made *= mix(0.62 + 0.62 * lumps.r, 0.45 + 0.85 * k.r, max(hard, 0.22));
	made *= 0.86 + fine.g * 0.28;

	// Ledges are earth like any other. A road has stones under it.
	float shallow = under + (fine.g - 0.5) * 0.09;
	float stones = COLOR.r * smoothstep(0.24, 0.2, shallow);
	made = mix(made, to_light(hardcore) * (0.4 + 0.9 * k.r), stones);
	made = mix(made, to_light(tar) * (0.6 + 0.6 * fine.r), COLOR.r * smoothstep(0.1, 0.085, shallow));
	// The turf hangs over the edge by a ragged bit.
	float over = 0.06 + 0.12 * hang * texture(grain, vec2(s * 0.9, 0.3)).g * texture(grain, vec2(s * 3.1, 0.7)).r * 2.0;
	float green = (1.0 - COLOR.r) * (1.0 - COLOR.b) * smoothstep(over + 0.015, over - 0.015, under);
	made = mix(made, to_light(turf) * (0.55 + 0.9 * fine.r), green);
	// Wet by the river.
	made *= mix(1.0, 0.5, COLOR.b);
	made *= mix(0.3, 1.0, COLOR.g);
	// And lost in the dark at the bottom.
	made *= smoothstep(-3.7, -2.5, place.y) * 0.6 + 0.4;

	float bump = mix(lumps.r * 0.05, k.g * 0.07, max(hard, 0.3));
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 nn = normalize(NORMAL);
	vec3 rx = cross(dy, nn);
	vec3 ry = cross(nn, dx);
	float det = dot(dx, rx);
	vec3 pull = sign(det) * (dFdx(bump) * rx + dFdy(bump) * ry);
	NORMAL = normalize(abs(det) * nn - pull * 0.9);
	ALBEDO = from_light(made);
	float vein = smoothstep(2.4, 2.45, down) * smoothstep(2.57, 2.52, down) * COLOR.g;
	EMISSION = from_light(to_light(seam) * vein * seam_glow * (0.35 + 0.9 * k.r) * (0.85 + 0.15 * sin(TIME * 0.8 + s * 2.0)));
	ROUGHNESS = mix(0.95, 0.4, COLOR.b);
	SPECULAR = 0.25;
}
