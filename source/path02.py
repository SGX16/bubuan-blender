"""Fixed spiral track in X-Z, mm, with a tangent exit into a straight guide."""

import math, bisect
from math import pi, cos, sin, exp, hypot, atan


def spiral(t):
    k = 16 / (2 * pi)
    R = 73 - k * (t - 0.4 * (1 - exp(-t / 0.4)))
    d = -k * (1 - exp(-t / 0.4))
    return (-335 - R * sin(t), 128 - R * cos(t), t - atan(d / R))


pts = [spiral(i / 800) for i in range(11000)]
arc = [0.0]
for a, b in zip(pts, pts[1:]):
    arc.append(arc[-1] + hypot(b[0] - a[0], b[1] - a[1]))


def track(s):
    if s >= 0:
        return (s - 335, 55, 0)
    i = bisect.bisect_left(arc, -s)
    f = (-s - arc[i - 1]) / (arc[i] - arc[i - 1])
    return tuple(a + f * (b - a) for a, b in zip(pts[i - 1], pts[i]))


def pose(index, fraction):
    return track(368 * fraction - 23 * (index + 0.5))
