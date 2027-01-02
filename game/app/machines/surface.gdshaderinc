// What every model is made of: paint with chipped edges, grime in the corners, and a glow.
// The models carry this in their colours: red is how much light gets in, green is where an
// edge would chip, and blue is a shade for each piece.
#include "res://app/light.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.6);
uniform vec3 under : source_color = vec3(0.7);
uniform float metal = 0.0;
uniform float rough = 0.6;
uniform float wear = 0.5;
uniform float grime = 0.4;
uniform float glow = 0.0;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

// White as it's hit, and dark while it's asleep. The alpha is how much. `burnt` is 1 for a part
// that's wrecked. A browser only has room for 256 things with values of their own, so there these
// belong to the material: see `Paints.shaded`.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 0.0);
uniform float burnt = 0.0;
#else
instance uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 0.0);
instance uniform float burnt = 0.0;
#endif

varying vec3 spot;
varying vec3 out_of;

vec4 grain_at(float size) {
	vec3 w = pow(abs(out_of), vec3(4.0));
	w /= w.x + w.y + w.z;
	return texture(grain, spot.zy * size * vec2(1.0, -1.0)) * w.x + texture(grain, spot.xz * size) * w.y + texture(grain, spot.xy * size * vec2(1.0, -1.0)) * w.z;
}
