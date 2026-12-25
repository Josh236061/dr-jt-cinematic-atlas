#version 300 es
precision highp float;

in vec2 screen;
out vec4 pixel;

uniform vec3 eye, forward, right, up, sun;
uniform vec3 skyHigh, skyLow, sunTint, seaDeep, seaShallow, mist;
uniform vec2 boat;
uniform float aspect, clock, focal;
uniform int chapter;
uniform sampler2D reflectionMap;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(128.13, 311.79))) * 43758.5453);
}

float noise(vec2 p) {
    vec2 cell = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x),
               mix(hash(cell + vec2(0, 1)), hash(cell + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
    return .52 * noise(p) + .27 * noise(p * 2.06 + 8.1)
         + .14 * noise(p * 4.23 - 3.8) + .07 * noise(p * 8.43 + 19.0);
}

vec3 sky(vec3 ray) {
    float altitude = max(ray.y, 0.0);
    float elevation = smoothstep(-.025, .59, ray.y);
    float sunDot = max(0.0, dot(ray, sun));
    float glow = pow(sunDot, 8.0) * exp(-3.4 * altitude);
    vec3 col = mix(skyLow * .85, skyHigh * .79, pow(elevation, .53));
    col = mix(col, sunTint, .59 * glow);
    col += sunTint * (.21 * pow(sunDot, 40.0) + .32 * pow(sunDot, 225.0));

    if (chapter == 2) {
        vec2 starField = vec2(ray.x, ray.y) * vec2(465., 245.);
        vec2 starCell = floor(starField);
        vec2 point = vec2(hash(starCell + 7.), hash(starCell - 11.)) * .66 + .17;
        float stars = (1.0 - smoothstep(.045, .18, length(fract(starField) - point)));
        col += vec3(.64, .86, 1.0) * stars * pow(hash(starCell), 25.0)
             * smoothstep(.05, .33, altitude) * (.78 + .22 * sin(clock + hash(starCell) * 18.0));
    }

    // Two wind-swept cloud decks separate against the horizon and light differently.
    vec2 plane = ray.xz / max(.10, ray.y + .22);
    vec2 wind = plane * vec2(2.9, 7.1) + vec2(clock * .069, clock * .022);
    float ribbons = fbm(wind + vec2(0., noise(wind * .56 + 3.) * 1.42));
    float pieces = fbm(plane * vec2(5.8, 14.7) + vec2(37. + clock * .11, 10.));
    float cloudness = smoothstep(.44, .67, ribbons) * smoothstep(-.01, .096, altitude);
    cloudness *= .70 + .30 * smoothstep(.32, .69, pieces);
    vec3 cloudDark = mix(skyHigh, vec3(.23, .15, .37), .60);
    vec3 cloudLight = mix(sunTint, vec3(.96, .51, .59), .48);
    if (chapter == 1) {
        cloudDark = vec3(.24, .39, .57);
        cloudLight = vec3(1., .77, .64);
    }
    if (chapter == 2) {
        cloudDark = vec3(.09, .06, .22);
        cloudLight = vec3(.50, .28, .67);
    }
    float neighbor = noise((wind + vec2(.11, -.22)) * 1.4);
    float lit = clamp((ribbons - neighbor) * 1.5 + .51 + .36 * glow, 0., 1.);
    vec3 cloudColor = mix(cloudDark, cloudLight, lit);
    col = mix(col, cloudColor, cloudness * (chapter == 2 ? .40 : .91));
    col += cloudLight * smoothstep(.57, .75, pieces) * (.05 + cloudness * .13);
    col += sunTint * pow(sunDot, 23.) * (1. - cloudness) * .12;

    if (chapter == 2) {
        float x = ray.x;
        for (int i = 0; i < 3; i++) {
            float k = float(i);
            float arc = .186 + .061 * k + .071 * sin(x * 4.1 + k * .69 - clock * .19)
                      + .037 * sin(x * 10. + clock * .23 + k);
            float band = (ray.y - arc) * (1.0 + .24 * k);
            float folds = sin(x * 18.3 + k * .83 - clock * .31 + ray.y * 2.9);
            float filamentPosition = x * 99. + folds * 1.7 + k * 7.3 + clock * .34;
            float filaments = noise(vec2(filamentPosition, band * 1.4));
            float rays = .52 + .48 * pow(.5 + .5 * cos(filamentPosition * 1.91), 4.);
            float curtain = exp(-max(0., band) * (7. + 11. * filaments))
                          * smoothstep(-.012, .014, band) * (.35 + .76 * filaments) * rays;
            float edge = exp(-abs(band) * 108.) * .37;
            float halo = exp(-abs(band) * 26.) * .11;
            float veil = smoothstep(-.76 + .10 * k, -.19 + .16 * k, x)
                       * (1.0 - smoothstep(.35, .82, x));
            vec3 aurora = mix(vec3(.075, 1.10, .65), vec3(.54, .32, .96),
                              smoothstep(.019, .15, band + .025 * folds));
            float reveal = smoothstep(14.8, 22., clock);
            col += aurora * (curtain + edge + halo) * veil * (.53 - .105 * k + .23 * reveal);
        }
        vec3 moonDir = normalize(vec3(.32, .199, -1.0));
        float moonDist = length(ray - moonDir);
        float moon = 1.0 - smoothstep(.037, .039, moonDist);
        vec2 surface = (ray.xy - moonDir.xy) * 105.;
        float crater = .54 + .46 * fbm(surface * 1.95 + 67.);
        float crescent = smoothstep(-.017, -.009, ray.x - moonDir.x + .35 * (ray.y - moonDir.y));
        col += vec3(.35, .61, .83) * (exp(-moonDist * 22.) * .17 + exp(-moonDist * 39.) * .12);
        col = mix(col, vec3(.72, .89, .98) * crater * (.51 + .63 * crescent), moon * .97);
    } else {
        float discRadius = chapter == 0 ? .038 : .026;
        float solar = 1.0 - smoothstep(discRadius - .002, discRadius, length(ray - sun));
        col += (vec3(1.0, .86, .61) + .28 * sunTint) * solar * (1.0 - .67 * cloudness);
    }

    return col;
}

vec3 water(vec3 ray) {
    float distance = min(eye.y / max(-ray.y, .00015), 1500.);
    vec2 p = eye.xz + distance * ray.xz;
    float moving = clock * 1.35;
    float a = dot(p, vec2(.80, 1.47)) - moving;
    float b = dot(p, vec2(-1.52, 1.05)) + moving * 1.39;
    float c = dot(p, vec2(.64, -2.42)) - moving * .58;
    float s = noise(p * .32 + vec2(clock * .12, 0));
    float fade = 1.0 - smoothstep(12., 85., distance);
    float surface = sin(a + s * 3.) * .39 + sin(b) * .31 + sin(c) * .23;
    vec2 derivative = vec2(.80, 1.47) * cos(a + s * 3.) * .036
                    + vec2(-1.52, 1.05) * cos(b) * .031
                    + vec2(.64, -2.42) * cos(c) * .018;
    derivative += vec2(cos(p.x * 8.3 - p.y * 4.5 + moving), cos(p.y * 7.5 + moving * .6))
                * .052 * fade;
    vec3 normal = normalize(vec3(derivative.x, 1.0, derivative.y));
    float incidence = max(0., dot(-ray, normal));
    float fresnel = pow(1. - incidence, 3.5);
    vec3 reflection = reflect(ray, normal);
    vec3 reflectedSky = sky(normalize(vec3(reflection.x, max(.016, reflection.y), reflection.z)));
    vec2 wobble = vec2(dot(normal.xz, right.xz), dot(normal.xz, forward.xz));
    wobble *= (.13 + .055 * fade) * (1. - smoothstep(130., 280., distance));
    vec4 reflectedObjects = texture(reflectionMap, screen * .5 + .5 + wobble);
    vec3 mirror = reflectedSky * (1. - reflectedObjects.a)
                + reflectedObjects.rgb * vec3(.74, .87, .95);
    vec3 col = mix(seaDeep * .77, seaShallow, clamp(.23 + .25 * surface + .27 * s, 0., 1.));
    col = mix(col, mirror, .34 + .58 * fresnel);
    float spec = max(0., dot(reflection, sun));
    col += sunTint * (.39 * pow(spec, 19.) + 1.04 * pow(spec, 91.)) * (.36 + .64 * fresnel);
    float line = pow(.5 + .5 * sin(a * 2.7 + sin(c) * 1.2 + s * 4.3), 12.);
    float whitecap = smoothstep(.63, .93, surface) * (line * .64 + .36);
    float refraction = pow(.5 + .5 * sin(a * 4.2 - b * 3.8 + surface * 2.1), 18.);
    vec3 dispersion = .58 + .42 * cos(6.283185 * (surface * .53 + vec3(.04, .67, .36)));
    col += dispersion * refraction * fade * (.020 + .045 * s)
         + seaShallow * line * (.039 + .032 * fade) + vec3(.39, .68, .69) * whitecap * fade * .19;

    float behind = p.y - boat.y;
    float wakeBand = abs(abs(p.x - boat.x + .045 * behind) - (.13 + .24 * behind));
    float foam = exp(-pow(wakeBand / (.13 + .035 * abs(behind)), 2.0)) * smoothstep(.05, 1.10, behind)
               * (1.0 - smoothstep(4.6, 12., behind));
    float wash = exp(-pow((p.x - boat.x) / (.16 + .14 * max(0., behind)), 2.))
               * smoothstep(-.10, .50, behind) * (1. - smoothstep(1.2, 4.8, behind));
    float bubbles = noise(p * 11.2 + vec2(0., moving * .65));
    col += vec3(.39, .68, .62) * (foam + wash * .42) * (.09 + .68 * bubbles * bubbles);
    if (chapter == 2) {
        col += vec3(.08, .49, .39) * exp(-pow((p.x + .6) / (3.0 + .15 * distance), 2.))
             * (.29 + .71 * line) * fresnel * .42;
    }
    return mix(col, mix(mist, reflectedSky, .40), smoothstep(55., 390., distance) * .70);
}

void main() {
    vec3 ray = normalize(forward + (screen.x * aspect * right + screen.y * up) * focal);
    vec3 col = ray.y < 0. ? water(ray) : sky(ray);
    float vignette = 1. - .23 * dot(screen * vec2(.68, .72), screen * vec2(.68, .72));
    vec3 graded = 1. - exp(-max(col, 0.) * vignette * 1.58);
    pixel = vec4(pow(graded, vec3(.96)), 1.);
}
