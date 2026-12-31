shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;
// The same, faintly, wherever a tree or a wall is in front of it.
#include "res://app/battle/show/trail.gdshaderinc"
