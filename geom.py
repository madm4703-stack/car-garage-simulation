"""Rectangle geometry: the space a car takes up, and the test that says
whether two cars would share any of it.

A car is not a point, so "is this space free?" cannot be answered with a
distance between two centres.  Every car is treated as a rectangle (its real
length and width) that is free to be rotated, and two rectangles are compared
with the separating-axis test, which is exact for any two angles.
"""

import math

import config as C


def footprint(x, z, heading, margin=0.0):
    """The four corners of a car standing at (x, z) facing ``heading``.

    ``margin`` makes the rectangle bigger on every side, which is how a
    safety gap is kept between two cars.
    """
    half_length = C.CAR_LENGTH * 0.5 + margin
    half_width = C.CAR_WIDTH * 0.5 + margin
    sin_h, cos_h = math.sin(heading), math.cos(heading)
    corners = []
    for forward, side in ((half_length, half_width),
                          (half_length, -half_width),
                          (-half_length, -half_width),
                          (-half_length, half_width)):
        corners.append((x + sin_h * forward + cos_h * side,
                        z + cos_h * forward - sin_h * side))
    return corners


def _axes(corners):
    """The two edge directions of a rectangle, which are its test axes."""
    axes = []
    for i in range(2):
        dx = corners[i + 1][0] - corners[i][0]
        dz = corners[i + 1][1] - corners[i][1]
        length = math.hypot(dx, dz) or 1.0
        axes.append((dx / length, dz / length))
    return axes


def _shadow(corners, axis):
    values = [x * axis[0] + z * axis[1] for x, z in corners]
    return min(values), max(values)


def rectangles_overlap(a, b):
    """True when the two convex rectangles share at least one point."""
    for axis in _axes(a) + _axes(b):
        a_min, a_max = _shadow(a, axis)
        b_min, b_max = _shadow(b, axis)
        if a_max <= b_min or b_max <= a_min:
            return False
    return True


def far_apart(x1, z1, x2, z2, margin=0.0):
    """Cheap round check: true when two cars cannot possibly touch."""
    reach = math.hypot(C.CAR_LENGTH, C.CAR_WIDTH) + margin
    return (x1 - x2) ** 2 + (z1 - z2) ** 2 > reach * reach


def separation(a, b):
    """Signed clearance between two rectangles.

    Positive is the free space between them, negative is how deep they are
    into each other, measured on the worst axis.  ``rectangles_overlap`` only
    says yes or no; this says how badly, which is what lets a car that somehow
    ended up on top of another one still drive itself apart instead of
    standing there for ever.
    """
    best = float("-inf")
    for axis in _axes(a) + _axes(b):
        a_min, a_max = _shadow(a, axis)
        b_min, b_max = _shadow(b, axis)
        best = max(best, b_min - a_max, a_min - b_max)
    return best


def gap_between(a, b):
    """Smallest distance between two rectangles (0.0 when they overlap)."""
    return max(0.0, separation(a, b))
