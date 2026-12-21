shader_type canvas_item;
// Endless ocean: procedural waves, depth color, foam crests, night & storm.

uniform vec2 u_origin = vec2(0.0);      // world center of this quad
uniform vec2 u_size = vec2(2048.0, 1536.0);
uniform vec3 u_deep : source_color = vec3(0.03, 0.16, 0.24);
uniform vec3 u_shallow : source_color = vec3(0.10, 0.42, 0.44);
uniform vec3 u_foam : source_color = vec3(0.75, 0.95, 0.92);
uniform float u_time = 0.0;
uniform float u_night = 0.0;            // 0 day .. 1 night
uniform float u_storm = 0.0;            // 0 calm .. 1 storm
uniform float u_detail = 1.0;           // zoom compensation

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash(i);
	float b = hash(i + vec2(1.0, 0.0));
	float c = hash(i + vec2(0.0, 1.0));
	float d = hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float amp = 0.55;
	for (int i = 0; i < 4; i++) {
		v += amp * vnoise(p);
		p = p * 2.02 + vec2(17.3, 9.1);
		amp *= 0.5;
	}
	return v;
}

void fragment() {
	vec2 w = u_origin + (UV - vec2(0.5)) * u_size;

	// large-scale depth variation (banks, channels)
	float depth = fbm(w * 0.00085 + vec2(u_time * 0.004, 0.0));
	float depth2 = fbm(w * 0.0022 - vec2(0.0, u_time * 0.003));
	float mixv = smoothstep(0.28, 0.78, depth * 0.72 + depth2 * 0.28);
	vec3 col = mix(u_deep, u_shallow, mixv * 0.9);

	// rolling swell
	float swell = sin(w.x * 0.020 + w.y * 0.012 + u_time * 1.1 + depth * 9.0);
	float swell2 = sin(w.x * -0.011 + w.y * 0.030 + u_time * 0.8 + depth2 * 7.0);
	float wave = swell * 0.6 + swell2 * 0.4;

	// crest foam, harsher in storms
	float crest = smoothstep(0.72 - 0.25 * u_storm, 0.99, wave);
	crest *= 0.35 + 0.65 * u_storm;
	// foam streaks (wind lines)
	float streak = smoothstep(0.75, 0.98, sin(w.x * 0.05 + w.y * 0.035 + u_time * 1.6 + depth * 20.0));
	crest = max(crest, streak * (0.18 + 0.5 * u_storm));
	col = mix(col, u_foam, clamp(crest, 0.0, 1.0) * 0.75);

	// wave shading (light from top-left)
	float shadev = 0.5 + 0.5 * wave;
	col *= 0.86 + 0.20 * shadev;

	// sparkle at day
	float sparkle = step(0.9975, hash(floor(w * 0.55) + floor(u_time * 2.0)));
	col += sparkle * 0.10 * (1.0 - u_night);

	// night + storm grading
	col *= mix(1.0, 0.34, u_night);
	col = mix(col, col * vec3(0.78, 0.84, 0.95), u_storm * 0.45);
	// moonlit sheen at night
	float moon = smoothstep(0.9, 1.0, sin(w.x * 0.004 + u_time * 0.15)) * u_night * 0.05;
	col += moon * vec3(0.6, 0.7, 0.9);

	COLOR = vec4(col, 1.0);
}
