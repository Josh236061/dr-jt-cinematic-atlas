"""Geometry and camera direction for the original short The Aurora Passage."""

from dataclasses import dataclass
import math
import random

import numpy as np


@dataclass(frozen=True)
class Scene:
    sky_high: tuple
    sky_low: tuple
    sun_tint: tuple
    sea_deep: tuple
    sea_shallow: tuple
    mist: tuple
    rock: tuple
    grass: tuple
    sand: tuple
    sun: tuple
    islands: tuple


SCENES = (
    Scene(
        (.20, .115, .39), (.88, .38, .43), (1.0, .61, .30),
        (.025, .12, .23), (.075, .33, .44), (.49, .31, .46),
        (.24, .24, .39), (.20, .39, .36), (.56, .37, .39), (-.12, .169, -1.),
        ((-9.4, -14., 6.7, 10., 7.7, -.32), (11.4, -22.5, 7.6, 10.0, 9.4, .5),
         (-15.7, -35., 11.2, 16., 11.6, -.1), (23., -53., 17., 14., 17., .2),
         (-2.5, -58., 9.8, 12.0, 8.4, .4), (-29., -71., 13., 14., 14., -.4),
         (4., -104., 18., 16., 15., -.7), (34., -101., 18., 19., 17., .2)),
    ),
    Scene(
        (.09, .32, .58), (.51, .68, .76), (1.0, .79, .49),
        (.017, .18, .24), (.055, .57, .54), (.39, .58, .65),
        (.22, .32, .34), (.28, .56, .33), (.62, .49, .32), (-.44, .31, -1.),
        ((-7.6, -10., 5.2, 10., 7.8, -.39), (13.5, -14., 7.3, 14.2, 9.5, .17),
         (-15.5, -25.5, 11.5, 17.3, 13.8, -.08), (9.0, -39., 9.0, 13.9, 10., .21),
         (-18.2, -57., 15.2, 20., 17., -.1), (30., -58., 14., 18., 20., -.3),
         (-.8, -80., 14., 12.5, 11., .4), (35.2, -108., 18., 28., 18., .2)),
    ),
    Scene(
        (.044, .034, .16), (.39, .16, .46), (.78, .34, .66),
        (.028, .075, .20), (.071, .33, .37), (.28, .19, .41),
        (.20, .22, .38), (.16, .39, .36), (.43, .32, .43), (-.70, .045, -1.),
        ((-13.5, -14., 7.6, 9., 4.7, -.24), (10.7, -19.5, 6.6, 10., 4.5, .37),
         (-13.8, -39., 12., 15., 11.2, -.18), (21., -34., 11., 16., 8., -.3),
         (12., -56.8, 11.3, 13., 11.5, .3), (-29.7, -79., 14., 17., 17., -.4),
         (.7, -95., 14., 15., 11.5, .02), (37.8, -91.5, 17., 20., 16., -.1)),
    )
)

CUTS = (0., 7.5, 15., 24.)
DURATION = CUTS[-1]


def unit(vector):
    vector = np.asarray(vector, dtype=np.float32)
    return vector / np.linalg.norm(vector)


class Mesh:
    def __init__(self):
        self.vertices = []

    def tri(self, a, b, c, pigment, material):
        ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = ab[1] * ac[2] - ab[2] * ac[1]
        ny = ab[2] * ac[0] - ab[0] * ac[2]
        nz = ab[0] * ac[1] - ab[1] * ac[0]
        length = math.sqrt(nx * nx + ny * ny + nz * nz)
        if length < 1e-9:
            return
        attributes = (nx / length, ny / length, nz / length, *pigment, material)
        self.vertices.extend((*a, *attributes, *b, *attributes, *c, *attributes))

    def quad(self, a, b, c, d, color, material):
        self.tri(a, b, c, color, material)
        self.tri(a, c, d, color, material)

    def array(self):
        return np.asarray(self.vertices, dtype=np.float32)


def trees(mesh, pos, height, width, rng):
    x, y, z = pos
    phase = rng.random() * math.tau
    color = (.086 + rng.random() * .08, .27 + rng.random() * .13, .20 + rng.random() * .13)
    tiers = ((0.10, .76, 1.0), (.36, .91, .77), (.56, 1.04, .52))
    orient = [(math.cos(phase + i * math.tau / 5), math.sin(phase + i * math.tau / 5))
              for i in range(5)]
    for layer, (low, high, diameter) in enumerate(tiers):
        radius = width * diameter
        rim = [(x + dx * radius, y + low * height, z + dz * radius) for dx, dz in orient]
        tip = (x + height * .10, y + high * height, z - height * .025)
        tint = tuple(channel * (1. + .12 * layer) for channel in color)
        for i in range(len(rim)):
            mesh.tri(rim[(i + 1) % len(rim)], rim[i], tip, tint, 1.)


def island(mesh, specification, seed, populated):
    x0, z0, radius_x, radius_z, height, angle = specification
    rng = random.Random(seed)
    peaks = [
        (-.22, -.20, .32, .47, .83), (.35, -.22, .25, .24, .51),
        (-.51, .15, .22, .35, .34), (.13, .36, .36, .25, .43),
        (.00, -.53, .23, .20, .30),
    ]
    peaks = [(x + rng.uniform(-.17, .17), z + rng.uniform(-.18, .18), sx, sz,
              h * rng.uniform(.73, 1.31)) for x, z, sx, sz, h in peaks]
    sin, cos = math.sin(angle), math.cos(angle)
    frequency = rng.uniform(1.2, 2.4)
    phase = rng.uniform(0., 6.)

    def point(u, v):
        x = x0 + u * radius_x * cos - v * radius_z * sin
        z = z0 + u * radius_x * sin + v * radius_z * cos
        r = math.hypot(u, v)
        coastline = r + .060 * math.sin(16.1 * u + 5.4 * v + phase)
        edge = max(0., 1.06 - coastline)
        if edge == 0.:
            return (x, -.46, z)
        heights = [
            magnitude * math.exp(-((u - px) / sx) ** 2 - ((v - pz) / sz) ** 2)
            for px, pz, sx, sz, magnitude in peaks
        ]
        summits = max(heights) * .87 + sum(heights) * .13
        ridge = (.062 * math.sin(25. * u + 7. * v + phase)
                 + .042 * math.sin(11. * v - 11. * u)
                 + .038 * math.sin(frequency * x + 2.4 * z)
                 + .023 * math.cos(19. * u + 32. * v))
        y = height * (.22 * edge ** 1.15 + (summits + ridge * edge ** .42)
                      * min(1., edge * 4.8)) - .26
        return (x, y, z)

    divisions = 65 if populated else 51
    grid = []
    for row in range(divisions + 1):
        points = []
        for col in range(divisions + 1):
            u = ((col + rng.uniform(-.29, .29)) / divisions * 2. - 1.) * 1.14
            v = ((row + rng.uniform(-.29, .29)) / divisions * 2. - 1.) * 1.14
            points.append(point(u, v))
        grid.append(points)
    for row in range(divisions):
        for col in range(divisions):
            a, b = grid[row][col:col + 2]
            d, c = grid[row + 1][col:col + 2]
            if max(a[1], b[1], c[1], d[1]) <= 0.:
                continue
            brightness = rng.uniform(.94, 1.06)
            color = (brightness, brightness, brightness)
            if (col + row) % 2 == 0:
                mesh.tri(a, d, c, color, 0.)
                mesh.tri(a, c, b, color, 0.)
            else:
                mesh.tri(a, d, b, color, 0.)
                mesh.tri(b, d, c, color, 0.)

    for _ in range(1050 if populated else 210):
        u, v = (rng.uniform(-.98, .98) for _ in range(2))
        if math.hypot(u, v) > .96:
            continue
        pos = point(u, v)
        if not .31 < pos[1] < height * .60:
            continue
        slope = abs(point(u + .014, v)[1] - pos[1]) / (.014 * radius_x)
        slope += abs(point(u, v + .014)[1] - pos[1]) / (.014 * radius_z)
        if slope > 1.50 or math.sin(u * 17. - v * 8.) * math.cos(v * 14.) < -.30:
            continue
        h = rng.uniform(.16, .72) * (1.0 if populated else 1.3)
        trees(mesh, (pos[0], pos[1] - .049, pos[2]), h, h * .32, rng)


def geography(index):
    mesh = Mesh()
    for number, specification in enumerate(SCENES[index].islands):
        island(mesh, specification, 583 + index * 117 + number * 29, number < 3)
    return mesh.array()


def position(second):
    chapter = int(second >= CUTS[1]) + int(second >= CUTS[2])
    local = second - CUTS[chapter]
    fraction = local / (CUTS[chapter + 1] - CUTS[chapter])
    z = -local * (1.04 if chapter == 1 else .72)
    x = .72 * math.sin(fraction * 1.85 + chapter * .53)
    craft = np.array((x, .151 + .049 * math.sin(second * 2.0), z), dtype=np.float32)
    if chapter == 0:
        eye = craft + (5.7 - 3.7 * fraction, 2.90 - 1.05 * fraction, 6.15 + .45 * fraction)
        target = craft + (-.28 + .40 * fraction, 1.25, -2.0)
    elif chapter == 1:
        eye = craft + (-3.45 - 1.00 * fraction, 3.35 + 1.23 * fraction, 5.68 - .55 * fraction)
        target = craft + (.65 - .49 * fraction, 1.21, -2.58)
    else:
        rise = fraction * fraction * (3. - 2. * fraction)
        eye = craft + (3.6 - 2.45 * rise, 1.63 + 1.45 * rise, 8.6 + 2.0 * rise)
        target = craft + (-.35 + .85 * rise, 2.55 + 1.43 * rise, -2.50)
    return chapter, craft, eye, target


def sail(canvas, transform, height, fore, aft, color, blink):
    seam = (.91, .66, .40)
    rows = 14
    columns = 18

    def at(u, v):
        sail_length = (1.0 - u) * (aft - fore)
        y = .43 + (height - .43) * u + .13 * math.sin(math.pi * v) * (1.0 - u)
        z = fore + sail_length * v - u * .26
        x = .055 - .27 * math.sin(math.pi * v) * math.sin(math.pi * (u * .74 + .09))
        flutter = blink * v * v * (.24 + .76 * u) * math.sin(8.8 * u + 4.1 * v)
        return transform((x + blink * u * v + flutter, y, z))

    for row in range(rows):
        for col in range(columns):
            u0, u1 = row / rows, (row + 1) / rows
            v0, v1 = col / columns, (col + 1) / columns
            scale = .92 + .08 * math.sin(col * .50) + .06 * math.cos(row * .65)
            tint = tuple(item * scale for item in color)
            canvas.quad(at(u0, v0), at(u0, v1), at(u1, v1), at(u1, v0), tint, 2.)
    for col in range(columns):
        v0, v1 = col / columns, (col + 1) / columns
        for u in (.022, .37, .66):
            canvas.quad(at(u, v0), at(u, v1), at(u + .005, v1), at(u + .005, v0), seam, 3.)


def travelers(second, center, chapter):
    mesh = Mesh()
    turn = -.15 + .15 * math.sin(second * .45 + .83)
    pitch = .035 * math.sin(second * 1.9)
    bank = .057 * math.sin(second * 1.40)
    sin, cos = math.sin(turn), math.cos(turn)

    def move(point):
        x, y, z = point
        return (center[0] + x * cos + z * sin + y * bank,
                center[1] + y + z * pitch - x * bank,
                center[2] + z * cos - x * sin)

    cedar = (.34, .103, .061)
    gold = (.96, .55, .25)
    hull = [(.0, -.15, -1.24), (.30, -.06, -.62), (.38, -.04, .15), (.25, -.034, .85),
            (-.25, -.034, .85), (-.38, -.04, .15), (-.30, -.06, -.62)]
    deck = [move((x, y + .30, z)) for x, y, z in hull]
    lower = [move((x * .65, y - .08, z * .94)) for x, y, z in hull]
    rim = [move((x * 1.008, y + .268, z)) for x, y, z in hull]
    for i in range(len(hull)):
        nxt = (i + 1) % len(hull)
        mesh.quad(lower[i], lower[nxt], rim[nxt], rim[i], cedar, 3.)
        mesh.quad(rim[i], rim[nxt], deck[nxt], deck[i], gold, 3.)
        mesh.tri(deck[i], deck[nxt], move((0., .15, 0.)), (.66, .33, .16), 3.)

    # Masts, spars and cabin lights are native geometry.
    for lead, tall, radius in ((-.48, 2.04, .036), (.29, 1.48, .024)):
        a, b = move((-radius, .085, lead)), move((radius, .085, lead))
        c, d = move((radius, tall, lead - .26)), move((-radius, tall, lead - .26))
        mesh.quad(a, b, c, d, (.41, .20, .10), 3.)
        mesh.quad(move((0., .085, lead - radius)), move((0., .085, lead + radius)),
                  move((0., tall, lead - .26 + radius)), move((0., tall, lead - .26 - radius)), gold, 3.)
    sail(mesh, move, 2.02, -.47, .58, (1.0, .48, .24), .065 * math.sin(second * 2.2))
    sail(mesh, move, 1.44, .30, 1.01, (1.0, .74, .39), .046 * math.sin(second * 2.9))
    mesh.tri(move((0., 2.025, -.74)), move((.14, 2.00, -.47)),
             move((0., 1.91, -.73)), (.89, .23, .31), 2.)
    for side in (-1., 1.):
        mesh.quad(move((.325 * side, .08, .12)), move((.319 * side, .09, .23)),
                  move((.312 * side, .18, .23)), move((.360 * side, .167, .12)), (.99, .71, .29), 5.)
        for start, end in (
            ((0., 2.03, -.73), (.33 * side, .31, .23)),
            ((0., 1.44, .04), (.23 * side, .31, .81)),
        ):
            x0, y0, z0 = start
            x1, y1, z1 = end
            mesh.quad(move((x0 - .008, y0, z0)), move((x0 + .008, y0, z0)),
                      move((x1 + .008, y1, z1)), move((x1 - .008, y1, z1)),
                      (.38, .26, .16), 3.)

    # A small flock provides a moving reference for the scale of the straits.
    for n in range(7):
        phase = second * 4.2 + n * 1.3
        x = -6.2 + n * 1.13 + .94 * math.sin(second * .27 + n * .29)
        z = -19.4 + n * .70 - (second % 7.5) * .67
        y = 3.05 + .32 * n + .23 * math.sin(second * .82 + n * .96)
        bird = (x, y, z)
        width = .25 + .055 * (n % 3)
        ink = (.10 + chapter * .025, .096, .18)
        for side in (-1., 1.):
            tip = (x + side * width, y + .16 * math.sin(phase), z + .06)
            bend = (x + side * width * .48, y + .074 * math.sin(phase + .4), z - .055)
            mesh.tri(bird, bend, (x + side * .035, y - .027, z + .13), ink, 4.)
            mesh.tri(bend, tip, (x + side * width * .70, bend[1] - .012, z + .10), ink, 4.)
    return mesh.array()
