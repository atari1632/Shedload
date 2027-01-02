// On a desktop, colours reach a shader as amounts of light, which can be added and mixed. In a
// browser they arrive as they're written, and are only turned into light once the shader has
// finished, so every mix would come out different. So a shader calls `to_light` on each colour
// it's given, and `from_light` on what it makes of them. On a desktop none of these does anything.
// What a shader writes out itself, such as `vec3(0.05)`, is light already, and so is BACKLIGHT.
// See docs/adr/0004.

#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
// The same sums as Godot's own, one way and the other.
vec3 to_light(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

vec3 from_light(vec3 c) {
	return max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416666667)) - 0.055, vec3(0.0));
}

// For what's added to the picture and not mixed into it, such as a beam. By then the picture has
// been made ready for the screen, so this is how much brighter the light would make middling ground.
vec3 from_light_on_top(vec3 c) {
	return from_light(c + 0.12) - from_light(vec3(0.12));
}
#else
vec3 to_light(vec3 c) {
	return c;
}

vec3 from_light(vec3 c) {
	return c;
}

vec3 from_light_on_top(vec3 c) {
	return c;
}
#endif
