#version 300 es
precision highp float;

in vec2 screen;
out vec4 pixel;

uniform vec3 eye, forward, right, up, sun;
uniform vec3 skyHigh, skyLow, sunTint, seaDeep, seaShallow, mist;
uniform vec2 boat;
uniform float aspect, clock, focal;
uniform int chapter;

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
    vec3 col = mix(skyLow, skyHigh, pow(elevation, .60));
    col = mix(col, sunTint, .68 * glow);
    col += sunTint * (.12 * pow(sunDot, 45.0) + .23 * pow(sunDot, 260.0));

    if (chapter == 2) {
        vec2 starField = vec2(ray.x, ray.y) * vec2(465., 245.);
        vec2 starCell = floor(starField);
        vec2 point = vec2(hash(starCell + 7.), hash(starCell - 11.)) * .66 + .17;
        float stars = (1.0 - smoothstep(.045, .18, length(fract(starField) - point)));
        col += vec3(.64, .86, 1.0) * stars * pow(hash(starCell), 25.0)
             * smoothstep(.05, .33, altitude) * (.78 + .22 * sin(clock + hash(starCell) * 18.0));
    }

    vec2 wind = vec2(ray.x * 5.9 + ray.y * .9, ray.y * 14.5) + vec2(clock * .033, 0);
    float ribbons = fbm(wind + vec2(0., fbm(wind * .52 + 3.) * 1.42));
    float pieces = fbm(wind * vec2(1.15, 1.72) + 37.);
    float cloudness = smoothstep(.46, .66, ribbons) * smoothstep(.02, .13, altitude);
    cloudness *= .53 + .47 * smoothstep(.32, .69, pieces);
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
    float lit = smoothstep(.44, .64, ribbons - .08 * noise(wind * 3.4)) * (.48 + .52 * glow);
    vec3 cloudColor = mix(cloudDark, cloudLight, lit);
    col = mix(col, cloudColor, cloudness * (chapter == 2 ? .31 : .86));
    col += cloudLight * smoothstep(.57, .73, pieces) * cloudness * .11;

    if (chapter == 2) {
        float x = ray.x;
        for (int i = 0; i < 3; i++) {
            float k = float(i);
            float arc = .224 + .059 * k + .088 * sin(x * 4.8 + k * .72 - clock * .16)
                      + .040 * sin(x * 11. + clock * .28 + k);
            float band = (ray.y - arc) * (1.0 + .24 * k);
            float filaments = fbm(vec2(x * 39.0 + .21 * k, ray.y * 2.4 - clock * .11));
            float curtain = exp(-max(0., band) * (10. + 16. * filaments))
                          * smoothstep(-.020, .020, band) * (.34 + .76 * filaments);
            float edge = exp(-abs(band) * 89.) * .24;
            float veil = smoothstep(-.76 + .10 * k, -.19 + .16 * k, x)
                       * (1.0 - smoothstep(.35, .82, x));
            vec3 aurora = mix(vec3(.16, .93, .62), vec3(.35, .30, .91),
                              smoothstep(.024, .155, band));
            col += aurora * (curtain + edge) * veil * (.67 - .12 * k);
        }
        vec3 moonDir = normalize(vec3(.32, .199, -1.0));
        float moonDist = length(ray - moonDir);
        float moon = 1.0 - smoothstep(.037, .039, moonDist);
        vec2 surface = (ray.xy - moonDir.xy) * 105.;
        float crater = .54 + .46 * fbm(surface * 1.95 + 67.);
        float crescent = smoothstep(-.017, -.009, ray.x - moonDir.x + .35 * (ray.y - moonDir.y));
        col += vec3(.35, .61, .83) * exp(-moonDist * 24.) * .17;
        col = mix(col, vec3(.72, .89, .98) * crater * (.43 + .57 * crescent), moon * .98);
    } else {
        float discRadius = chapter == 0 ? .038 : .026;
        float solar = 1.0 - smoothstep(discRadius - .002, discRadius, length(ray - sun));
        col = mix(col, vec3(1.0, .92, .70) + .12 * sunTint, solar * (1.0 - .53 * cloudness));
    }

    return col;
}

vec3 water(vec3 ray, vec3 skyColor) {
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
    float fresnel = pow(1. - incidence, 4.6);
    vec3 reflection = reflect(ray, normal);
    vec3 col = mix(seaDeep, seaShallow, clamp(.31 + .35 * surface + .23 * s, 0., 1.));
    col = mix(col, mix(skyHigh, skyLow, pow(1.0 - clamp(reflection.y, 0., 1.), 5.5)),
              .19 + .48 * fresnel);
    float spec = max(0., dot(reflection, sun));
    col += sunTint * (.65 * pow(spec, 19.) + 1.24 * pow(spec, 92.)) * (.30 + .70 * fresnel);
    float line = pow(.5 + .5 * sin(a * 2.7 + sin(c) * 1.2 + s * 4.3), 12.);
    float whitecap = smoothstep(.63, .93, surface) * (line * .64 + .36);
    col += seaShallow * line * (.044 + .028 * fade) + vec3(.39, .68, .69) * whitecap * fade * .19;

    float behind = p.y - boat.y;
    float wakeBand = abs(abs(p.x - boat.x + .045 * behind) - (.18 + .22 * behind));
    float foam = exp(-pow(wakeBand / (.13 + .035 * abs(behind)), 2.0)) * smoothstep(.05, 1.10, behind)
               * (1.0 - smoothstep(4.6, 12., behind));
    col += vec3(.34, .57, .56) * foam * (.22 + .70 * noise(p * 9.0 + moving * .3));
    if (chapter == 2) {
        col += vec3(.08, .49, .39) * exp(-pow((p.x + .6) / (3.0 + .15 * distance), 2.))
             * (.29 + .71 * line) * fresnel * .42;
    }
    return mix(col, mix(mist, skyColor, .46), smoothstep(35., 240., distance) * .75);
}

void main() {
    vec3 ray = normalize(forward + (screen.x * aspect * right + screen.y * up) * focal);
    vec3 skyColor = sky(ray);
    vec3 col = ray.y < 0. ? water(ray, skyColor) : skyColor;
    float vignette = 1. - .22 * dot(screen * vec2(.68, .72), screen * vec2(.68, .72));
    pixel = vec4(clamp(col * vignette, 0., 1.), 1.);
}
