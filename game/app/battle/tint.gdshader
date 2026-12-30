shader_type canvas_item;
// Mixes one colour into a picture, so that a hit can flash white. The alpha is how much.

uniform vec4 tint = vec4(1.0, 1.0, 1.0, 0.0);

void fragment() {
	COLOR.rgb = mix(COLOR.rgb, tint.rgb, tint.a);
}
