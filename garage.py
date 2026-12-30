"""The garage building, its parking bays and the two barrier gates."""

from OpenGL.GL import *

import config as C
from glutils import (draw_box, draw_cylinder, draw_flat_rect,
                     draw_ground_quad, set_material)


class ParkingSpot:
    """One numbered parking bay.  ``car`` is the car parked in it (or None)."""

    def __init__(self, number, x, z):
        self.number = number
        self.x = x
        self.z = z
        self.car = None

    @property
    def side(self):
        return -1.0 if self.x < 0 else 1.0


class Gate:
    """A boom barrier that swings up when a car is allowed through."""

    def __init__(self, x, z, width):
        self.x = x
        self.z = z
        self.width = width
        self.angle = 0.0          # 0 = closed, 90 = fully open
        self.target = 0.0

    def open(self):
        self.target = 90.0

    def close(self):
        self.target = 0.0

    @property
    def is_open(self):
        return self.angle >= C.GATE_OPEN_ANGLE

    @property
    def post_x(self):
        return self.x - self.width * 0.5

    def update(self, dt):
        speed = 170.0 * dt
        if self.angle < self.target:
            self.angle = min(self.target, self.angle + speed)
        elif self.angle > self.target:
            self.angle = max(self.target, self.angle - speed)

    def draw(self):
        pivot = self.post_x

        # post
        set_material((0.35, 0.36, 0.38), specular=(0.4, 0.4, 0.4), shininess=40.0)
        draw_box(0.30, 1.25, 0.30, (pivot, 0.62, self.z))

        # boom, striped red and white
        glPushMatrix()
        glTranslatef(pivot, 1.15, self.z)
        glRotatef(self.angle, 0.0, 0.0, 1.0)
        segments = 5
        seg = self.width / segments
        for i in range(segments):
            if i % 2 == 0:
                set_material((0.75, 0.09, 0.10), specular=(0.6, 0.6, 0.6), shininess=60.0)
            else:
                set_material((0.92, 0.92, 0.92), specular=(0.6, 0.6, 0.6), shininess=60.0)
            draw_box(seg, 0.13, 0.13, (seg * (i + 0.5), 0.0, 0.0))
        glPopMatrix()


class Garage:
    """Static geometry plus the ten bays and the two gates."""

    def __init__(self):
        self.spots = []
        number = 1
        for side in (-1.0, 1.0):
            for i in range(C.SPOT_COUNT):
                z = C.SPOT_FIRST_Z - i * C.SPOT_WIDTH
                self.spots.append(ParkingSpot(number, side * C.SPOT_ROW_CENTRE, z))
                number += 1
        self.entry_gate = Gate(C.ENTRY_GATE_X, C.GATE_Z, C.GATE_WIDTH)
        self.exit_gate = Gate(C.EXIT_GATE_X, C.GATE_Z, C.GATE_WIDTH)

    # ------------------------------------------------------------- geometry
    def draw_floor(self):
        # asphalt of the whole yard, out to the far end of the approach road
        # so a queue of arriving cars is always standing on tarmac
        draw_ground_quad(-160.0, -30.0, 160.0, 240.0, 0.0,
                         (0.15, 0.16, 0.18))
        # concrete floor inside the garage
        draw_ground_quad(-C.GARAGE_HALF_WIDTH, C.GARAGE_BACK_Z,
                         C.GARAGE_HALF_WIDTH, C.GARAGE_FRONT_Z, 0.01,
                         (0.24, 0.25, 0.27))

        white = (0.92, 0.92, 0.92)
        yellow = (0.93, 0.75, 0.15)

        # lane markings outside
        z = 2.0
        while z < C.ROAD_DRAW_Z - 4.0:
            draw_flat_rect(C.ENTRY_GATE_X - 0.12, z, C.ENTRY_GATE_X + 0.12, z + 2.4, 0.02, white)
            draw_flat_rect(C.EXIT_GATE_X - 0.12, z, C.EXIT_GATE_X + 0.12, z + 2.4, 0.02, white)
            z += 4.5
        draw_flat_rect(-9.6, C.GARAGE_FRONT_Z, -9.3, C.ROAD_DRAW_Z, 0.02, white, 0.55)
        draw_flat_rect(9.3, C.GARAGE_FRONT_Z, 9.6, C.ROAD_DRAW_Z, 0.02, white, 0.55)

        # a slightly darker patch of floor for each bay, then its outline
        for spot in self.spots:
            x0 = spot.x - spot.side * C.SPOT_DEPTH * 0.5
            x1 = spot.x + spot.side * C.SPOT_DEPTH * 0.5
            draw_ground_quad(min(x0, x1), spot.z - C.SPOT_WIDTH * 0.5,
                             max(x0, x1), spot.z + C.SPOT_WIDTH * 0.5, 0.015,
                             (0.20, 0.21, 0.23))

        for spot in self.spots:
            x0 = spot.x - spot.side * C.SPOT_DEPTH * 0.5
            x1 = spot.x + spot.side * C.SPOT_DEPTH * 0.5
            z0 = spot.z - C.SPOT_WIDTH * 0.5
            z1 = spot.z + C.SPOT_WIDTH * 0.5
            draw_flat_rect(min(x0, x1), z0, max(x0, x1), z0 + 0.16, 0.02, white)
            draw_flat_rect(min(x0, x1), z1 - 0.16, max(x0, x1), z1, 0.02, white)
            # guide line down the middle of the bay
            draw_flat_rect(spot.x - 0.06, z0 + 0.16, spot.x + 0.06, z1 - 0.16, 0.02, white, 0.25)

        # stop lines in front of the two barriers
        for lane, z in ((C.ENTRY_GATE_X, C.ENTRY_STOP_Z),
                        (C.EXIT_GATE_X, C.EXIT_STOP_Z)):
            draw_flat_rect(lane - 1.7, z - 0.16, lane + 1.7, z + 0.16, 0.02, white)

        # aisle edge lines
        draw_flat_rect(-C.AISLE_HALF_WIDTH - 0.08, C.GARAGE_BACK_Z + 0.4,
                       -C.AISLE_HALF_WIDTH + 0.08, C.GARAGE_FRONT_Z, 0.02, yellow)
        draw_flat_rect(C.AISLE_HALF_WIDTH - 0.08, C.GARAGE_BACK_Z + 0.4,
                       C.AISLE_HALF_WIDTH + 0.08, C.GARAGE_FRONT_Z, 0.02, yellow)

    def draw_walls(self, roof=True):
        wall = (0.50, 0.51, 0.55)
        dark = (0.40, 0.41, 0.44)
        set_material(wall, specular=(0.15, 0.15, 0.15), shininess=20.0)

        h = C.GARAGE_HEIGHT
        t = 0.35
        half = C.GARAGE_HALF_WIDTH

        # back and side walls
        draw_box(half * 2.0, h, t, (0.0, h * 0.5, C.GARAGE_BACK_Z))
        for sx in (-1, 1):
            draw_box(t, h, C.GARAGE_FRONT_Z - C.GARAGE_BACK_Z,
                     (sx * half, h * 0.5,
                      (C.GARAGE_FRONT_Z + C.GARAGE_BACK_Z) * 0.5))

        # the front is open so the parking can be seen: a header beam and
        # slim columns that frame the wide gate opening
        columns = [-half + 0.3,
                   C.ENTRY_GATE_X - C.GATE_WIDTH * 0.5 - 0.3,
                   C.EXIT_GATE_X + C.GATE_WIDTH * 0.5 + 0.3,
                   half - 0.3]
        for x in sorted(set(round(c, 3) for c in columns)):
            draw_box(0.42, h, 0.42, (x, h * 0.5, C.GARAGE_FRONT_Z))

        # parapet along the top of the walls
        set_material((0.52, 0.53, 0.56), specular=(0.1, 0.1, 0.1), shininess=16.0)
        draw_box(half * 2.0, 0.45, 0.45, (0.0, h + 0.22, C.GARAGE_BACK_Z))
        for sx in (-1, 1):
            draw_box(0.45, 0.45, C.GARAGE_FRONT_Z - C.GARAGE_BACK_Z,
                     (sx * half, h + 0.22,
                      (C.GARAGE_FRONT_Z + C.GARAGE_BACK_Z) * 0.5))

        # roof slab and the beams under it
        if roof:
            set_material(dark, specular=(0.1, 0.1, 0.1), shininess=12.0)
            draw_box(half * 2.0 + 0.8, 0.30, C.GARAGE_FRONT_Z - C.GARAGE_BACK_Z + 0.4,
                     (0.0, h + 0.15, (C.GARAGE_FRONT_Z + C.GARAGE_BACK_Z) * 0.5))
            for z in (-6.0, -11.0, -16.0, -21.0, -25.0):
                draw_box(half * 2.0, 0.25, 0.35, (0.0, h - 0.2, z))

            # ceiling light strips
            set_material((0.95, 0.95, 0.85), emission=(0.85, 0.85, 0.7), shininess=80.0)
            for z in (-6.0, -11.0, -16.0, -21.0):
                draw_box(3.2, 0.10, 0.45, (0.0, h - 0.38, z))

        # pillars along the side walls
        set_material(wall, specular=(0.1, 0.1, 0.1), shininess=16.0)
        for sx in (-1, 1):
            for z in (-6.0, -12.5, -19.0, -25.0):
                draw_box(0.45, h, 0.45, (sx * (half - 0.35), h * 0.5, z))

    def draw_signs(self):
        # guard booth on the forecourt, beside the two lanes
        set_material((0.82, 0.80, 0.72), specular=(0.2, 0.2, 0.2), shininess=30.0)
        draw_box(2.0, 2.4, 2.0, (-7.2, 1.2, 1.6))
        set_material((0.10, 0.30, 0.45), specular=(0.9, 0.9, 0.9), shininess=90.0)
        draw_box(2.06, 0.9, 2.06, (-7.2, 1.75, 1.6))

        # parking sign on a pole
        set_material((0.35, 0.36, 0.38), shininess=30.0)
        glPushMatrix()
        glTranslatef(11.5, 1.5, 8.0)
        draw_cylinder(0.09, 3.0, 12)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(11.5, 3.4, 8.0)
        set_material((0.10, 0.35, 0.60), specular=(0.6, 0.6, 0.6), shininess=60.0)
        draw_box(1.4, 1.4, 0.12, (0.0, 0.0, 0.0))
        glPopMatrix()

    def draw_gates(self):
        self.entry_gate.draw()
        self.exit_gate.draw()
