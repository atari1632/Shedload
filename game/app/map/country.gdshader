shader_type spatial;
// The country on the world map. Its colours are painted on, and grain and bare rock are added here.
#include "res://app/light.gdshaderinc"

uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform sampler2D cliff : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(14.0, 8.0);

varying vec3 place;
varying vec3 slope;

void vertex() {
	place = VERTEX;
	slope = NORMAL;
}

void fragment() {
	vec2 p = place.xz;
	vec4 close = texture(grain, p * 0.9);
	vec4 finer = texture(grain, p * 2.7);
	vec3 made = to_light(texture(paint, p / size + (close.rg - 0.5) * 0.006).rgb);
	made *= 0.72 + close.r * 0.32 + finer.g * 0.28;
	float steep = smoothstep(0.88, 0.72, slope.y + (close.r - 0.5) * 0.2);
	if (steep > 0.0) {
		float k = textureLod(cliff, vec2(place.x + place.z, -place.y * 1.3) * 1.1, 1.0).r;
		made = mix(made, mix(made, vec3(0.16, 0.14, 0.13), 0.45) * (0.45 + 0.9 * k), steep);
	}
	// Wet by the sea.
	made *= mix(1.0, 0.6, smoothstep(0.03, -0.04, place.y));
	float bump = finer.g * 0.02 + close.r * 0.03;
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 nn = normalize(NORMAL);
	vec3 rx = cross(dy, nn);
	vec3 ry = cross(nn, dx);
	float det = dot(dx, rx);
	vec3 pull = sign(det) * (dFdx(bump) * rx + dFdy(bump) * ry);
	NORMAL = normalize(abs(det) * nn - pull * 0.8);
	ALBEDO = from_light(made);
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
}
