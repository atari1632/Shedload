// Paint with chips, dirt and shade, for whatever is drawn like a machine. It goes after
// `surface.gdshaderinc`.

void fragment() {
	vec4 g = grain_at(1.7);
	vec4 fine = grain_at(5.0);
	float open = COLOR.r;
	float shade = 0.93 + COLOR.b * 0.14;

	// Chips along the edges, and a few in the middle of things.
	float edge = smoothstep(0.62 - wear * 0.34, 0.68 - wear * 0.34, fine.g * 0.65 + g.r * 0.35) * COLOR.g;
	float spots = smoothstep(0.80 - wear * 0.05, 0.83 - wear * 0.05, g.g * 0.55 + g.r * 0.45) * step(0.01, wear);
	float bare = clamp(max(edge * step(0.01, wear), max(spots, fine.a * wear * 0.55)), 0.0, 1.0);

	vec3 paint = to_light(colour);
	vec3 hit = to_light(tint.rgb);
	vec3 made = mix(paint * shade * (0.9 + g.g * 0.2), to_light(under) * (0.85 + g.g * 0.3), bare);
	// Dirt runs down, and gathers where the rain doesn't reach.
	float dirt = clamp(smoothstep(0.42, 0.9, g.b * 0.6 + g.r * 0.4) * 0.55 + (1.0 - open) * 0.8, 0.0, 1.0) * grime;
	made = mix(made, vec3(0.055, 0.045, 0.034), dirt * 0.62);
	made *= mix(0.45, 1.0, open);
	made = mix(made, vec3(0.022, 0.02, 0.02) * (0.6 + g.g), burnt * 0.86);

	made = mix(made, hit, tint.a);
	METALLIC = mix(mix(metal, 0.85, bare * step(0.05, metal + wear * 0.2)), 0.0, max(dirt * 0.8, burnt * 0.8));
	ROUGHNESS = clamp(mix(mix(rough, 0.36, bare * 0.7), 0.95, max(dirt * 0.7, burnt * 0.8)) + (fine.g - 0.5) * 0.18, 0.04, 1.0);
	AO = open;
	AO_LIGHT_AFFECT = 0.35;
	// Any brighter, and a red lamp would look white.
	float lit = min(glow, 0.55 + glow * 0.28);
	ALBEDO = from_light(made * (1.0 - 0.75 * min(glow, 1.0)));
	EMISSION = from_light(paint * paint * lit * 1.5 * (1.0 - burnt * 0.95) * (1.0 - tint.a) + hit * tint.a * step(0.5, hit.r) * 0.7);
#ifdef ON_TOP
	// Drawn with the see-through things, which come after the ghost and the way there.
	ALPHA = 1.0;
#endif
}
