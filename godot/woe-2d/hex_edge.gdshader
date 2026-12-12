shader_type canvas_item;

// Nudge each hex vertex outward so neighbors overlap by about a pixel.
// The rasterizer otherwise leaves the clear color in the shared edge.
uniform float columns = 3.0;
uniform vec2 tile_size = vec2(84.0, 96.0);
uniform float bleed_px = 1.15;

void vertex() {
	float u = UV.x * columns;
	if (u >= columns - 0.001) {
		u = columns;
	}
	vec2 tile_uv = vec2(fract(u), UV.y);
	vec2 from_center = (tile_uv - vec2(0.5)) * tile_size;
	float len = length(from_center);
	if (len > 0.001) {
		VERTEX += from_center / len * bleed_px;
	}
}
