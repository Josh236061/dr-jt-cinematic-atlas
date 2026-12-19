#version 300 es
precision highp float;

in vec3 world, normal, pigment;
in float material;
out vec4 pixel;

uniform vec3 eye, sun, sunTint, mist, rock, grass, sand;
uniform int chapter;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(93.41, 45.87))) * 45462.232);
}

float noise(vec2 p) {
    vec2 cell = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(cell), hash(cell + vec2(1., 0.)), f.x),
               mix(hash(cell + vec2(0., 1.)), hash(cell + vec2(1., 1.)), f.x), f.y);
}

void main() {
    if (world.y < .011) discard;

    vec3 n = normalize(normal);
    vec3 color = pigment;
    float light = max(0., dot(n, sun));
    float distance = length(world - eye);
    if (material < .5) {
        float granite = noise(world.xz * 2.08 + world.y * 5.7);
        float detail = noise(world.xz * 8.8 + world.y * 13.);
        float strata = .5 + .5 * sin(world.y * 13.5 + world.x * 1.63 + world.z * 1.2 + 4. * granite);
        float cover = smoothstep(.49, .86, n.y + .11 * granite - .12 * smoothstep(4., 12., world.y));
        color = mix(rock * (.65 + .43 * granite + .17 * strata), grass * (.67 + .36 * granite), cover);
        float beach = 1. - smoothstep(.12, .53, world.y + granite * .12);
        color = mix(color, sand * (.87 + .17 * detail), beach);
        color *= pigment * (.88 + detail * .23);
        float bounce = .46 + .25 * max(n.y, 0.) + .35 * light;
        color = color * bounce + sunTint * (light * (.09 + .06 * cover));
        color *= .78 + .22 * smoothstep(.03, .9, world.y);
        color += vec3(.078, .38, .40) * (1. - smoothstep(.015, .061, world.y)) * (.16 + .35 * granite);
    } else if (material < 1.5) {
        color = pigment * (.52 + .26 * max(n.y, 0.) + .43 * light) + sunTint * light * .077;
    } else if (material < 2.5) {
        color *= .65 + .31 * abs(dot(n, sun)) + .10 * max(n.y, 0.);
        color += sunTint * pow(abs(dot(n, sun)), 2.) * .13;
        color *= .97 + .03 * sin(world.y * 131. + world.z * 5.);
    } else if (material < 3.5) {
        color = pigment * (.54 + .49 * light + .13 * max(n.y, 0.)) + sunTint * light * .065;
    }

    float haze = 1. - exp(-distance * (chapter == 2 ? .0081 : .0102));
    if (material > 1.5) haze *= .66;
    color = mix(color, mist, haze * (.95 - .15 * smoothstep(0., 7., world.y)));
    pixel = vec4(clamp(color, 0., 1.), 1.);
}
