"""The car: its 3D model, and the path-following logic that drives it.

A car is a small set of boxes and four cylinders.  It follows a *path*: a list
of waypoints ``(x, z, kind, direction, speed)``.  The car steers towards the
next waypoint and is limited by a maximum turn rate, so it takes the corners
as smooth arcs instead of snapping to the waypoint.

``direction`` is +1 when the car drives nose first along the path and -1 when
it reverses, which is how a car backs out of its bay on the way out.  ``kind``
is ``"in"`` / ``"out"`` on the waypoint that sits on a barrier stop line, so
the simulation knows where a car has to wait for the arm.
"""

import math

from OpenGL.GL import *

import config as C
from geom import footprint
from glutils import draw_box, draw_cylinder, draw_disk, set_material

BODY_COLORS = [
    (0.72, 0.09, 0.11),   # red
    (0.11, 0.24, 0.55),   # blue
    (0.86, 0.86, 0.88),   # white
    (0.13, 0.13, 0.15),   # black
    (0.55, 0.58, 0.62),   # silver
    (0.10, 0.35, 0.22),   # green
    (0.85, 0.52, 0.09),   # orange
    (0.30, 0.12, 0.42),   # purple
]


def wrap_pi(angle):
    """Fold an angle into (-pi, pi] so steering always turns the short way."""
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle <= -math.pi:
        angle += 2.0 * math.pi
    return angle


def waypoint(x, z, kind=None, direction=1, speed=C.CAR_LOT_SPEED):
    return (x, z, kind, direction, speed)


def arc(x, z, heading, radius, turn_deg, steps=16, speed=C.CAR_LOT_SPEED,
        direction=1):
    """Sample a circular arc as waypoints.

    ``heading`` is the angle the car faces before the turn (0 = +z,
    pi/2 = +x).  ``turn_deg`` is signed and decides which way the nose
    swings.  ``direction`` -1 samples the same curve driven in reverse: the
    car travels ``radius * turn`` backwards, so the tail leads.
    """
    end = heading + math.radians(turn_deg)
    # signed radius: positive when the turn goes one way, negative the other,
    # and flipped again when the same curve is driven in reverse
    signed_radius = radius * direction * (1.0 if turn_deg > 0 else -1.0)
    points = []
    for i in range(1, steps + 1):
        h = heading + (end - heading) * i / steps
        points.append(waypoint(
            x + signed_radius * (math.cos(heading) - math.cos(h)),
            z + signed_radius * (math.sin(h) - math.sin(heading)),
            None, direction, speed))
    return points


def entry_path(spot, start_z=C.ROAD_END_Z):
    """Road -> barrier -> down the lane -> one quarter circle into the bay."""
    lane = C.ENTRY_GATE_X
    radius = C.PARK_ARC_RADIUS
    path = [
        waypoint(lane, start_z, None, 1, C.CAR_ROAD_SPEED),
        waypoint(lane, 12.0, None, 1, C.CAR_ROAD_SPEED),
        waypoint(lane, C.ENTRY_STOP_Z, "in", 1, C.CAR_LOT_SPEED),
        # slow down before the turn: at full speed the steering limit cannot
        # follow the arc and the car would end up parked slightly askew
        waypoint(lane, spot.z + radius, None, 1, C.CAR_PARK_SPEED * 1.2),
    ]
    # A left bay is a left turn, a right bay a right turn: either way the car
    # ends up in the middle of its own bay facing the back wall.
    turn = 90.0 if spot.side < 0 else -90.0
    path += arc(lane, spot.z + radius, math.pi, radius, turn,
                steps=18, speed=C.CAR_PARK_SPEED)
    path.append(waypoint(spot.x, spot.z, None, 1, C.CAR_PARK_SPEED))
    return path


def exit_path(spot):
    """Back out of the bay the way the car came in, then drive out.

    The car is parked nose-in, so it cannot simply drive off.  It reverses
    straight back along the centre line of its own bay until its nose is
    clear of the cars parked on either side, then keeps reversing through a
    quarter arc that swings its nose towards the exit, and only then drives
    forward up the leaving lane and out.
    """
    side = spot.side
    lane = C.EXIT_GATE_X
    radius = C.EXIT_ARC_RADIUS
    # 1. straight back, out of the bay and across to the middle of the aisle
    path = [
        waypoint(spot.x, spot.z, None, -1, C.CAR_REVERSE_SPEED),
        waypoint(side * 2.0, spot.z, None, -1, C.CAR_REVERSE_SPEED),
    ]
    # 2. keep reversing while the nose swings round to face the exit (+z)
    turn = 90.0 if side < 0 else -90.0
    path += arc(side * 2.0, spot.z, side * math.pi * 0.5, radius, turn,
                steps=16, speed=C.CAR_REVERSE_SPEED, direction=-1)
    # 3. drive forward up the leaving lane and away
    path += [
        waypoint(lane, spot.z + 4.0, None, 1, C.CAR_LOT_SPEED),
        waypoint(lane, C.EXIT_STOP_Z, "out", 1, C.CAR_LOT_SPEED),
        waypoint(lane, C.GATE_Z + 2.8, None, 1, C.CAR_LOT_SPEED),
        waypoint(lane, C.ROAD_END_Z, None, 1, C.CAR_ROAD_SPEED),
    ]
    return path


class Car:
    """One car: a model, a pose and a path to follow."""

    def __init__(self, color, path, intent, commit_at=0):
        self.color = color
        self.path = path
        self.intent = intent          # "enter" or "exit"
        self.commit_at = commit_at    # waypoint where it must wait for the aisle
        self.wp = 1 if len(path) > 1 else 0
        self.x, self.z = path[0][0], path[0][1]
        self.heading = math.pi
        self.direction = 1
        self.last_direction = 1
        self.speed = 0.0
        self.hold = False             # set by the scene: wait for space / the arm
        self.started = False          # allowed into the garage by the scene
        self.wait = 0.0               # how long it has been waiting there
        self.state = "driving"        # driving -> parked -> gone
        self.wheel_spin = 0.0
        self.spot = None
        self.screen = (0, 0)          # last projected screen position
        self.blocked = False          # the last move was refused
        self.speed_cap = None         # set by the scene: ease off for a car ahead

    # ---------------------------------------------------------------- logic
    def next_waypoint(self):
        if self.wp < len(self.path):
            return self.path[self.wp]
        return None

    def next_gate(self):
        """``"in"`` / ``"out"`` when the car is heading for a barrier."""
        wp = self.next_waypoint()
        if wp is None or self.state != "driving":
            return None
        return wp[2] if wp[2] in ("in", "out") else None

    def distance_to_waypoint(self):
        wp = self.next_waypoint()
        if wp is None:
            return 0.0
        return math.hypot(wp[0] - self.x, wp[1] - self.z)

    def at_commit_point(self):
        """True while the car waits where it needs permission to go on."""
        if self.wp < self.commit_at:
            return False
        if self.intent == "exit":
            return True
        return self.distance_to_waypoint() < 1.6

    def pose(self):
        return (self.x, self.z, self.heading, self.wp, self.wheel_spin,
                self.speed, self.direction, self.last_direction)

    def restore(self, pose):
        (self.x, self.z, self.heading, self.wp, self.wheel_spin,
         self.speed, self.direction, self.last_direction) = pose

    def corners(self, margin=0.0):
        return footprint(self.x, self.z, self.heading, margin)

    def nose_z(self):
        return min(p[1] for p in self.corners())

    def tail_z(self):
        return max(p[1] for p in self.corners())

    def advance(self, pose, dt, hold, speed_cap=None):
        """One frame of driving worked out from ``pose`` alone.

        It returns ``(new_pose, arrived)`` and never touches the car itself,
        so the scene can ask "where would this car be in a moment?" and follow
        its real trajectory instead of guessing with a box pushed ahead.
        """
        x, z, heading, wp, wheel, speed, direction, last_direction = pose
        path = self.path
        last = len(path) - 1

        # steer for a waypoint a little way ahead: the ones already reached
        # are skipped so the car does not circle the point it just passed
        while wp < last:
            px, pz, kind = path[wp][:3]
            dx, dz = px - x, pz - z
            distance = math.hypot(dx, dz)
            if kind is not None and hold:
                break
            if distance < 0.9:
                wp += 1
                continue
            ahead = dx * math.sin(heading) + dz * math.cos(heading)
            if direction > 0 and distance < 2.5 and ahead < 0.0:
                wp += 1
                continue
            break

        px, pz, kind, wp_direction, cruise = path[wp]
        dx, dz = px - x, pz - z
        distance = math.hypot(dx, dz)
        if wp == last and distance < C.CAR_ARRIVE_DISTANCE:
            return (x, z, heading, wp, wheel, 0.0, direction,
                    last_direction), True

        direction = wp_direction

        # steer towards the waypoint, limited by the maximum turn rate
        target = math.atan2(dx, dz)
        if direction < 0:
            target += math.pi

        # On the last stretch the car has to end up straight in its bay, so
        # instead of steering at the goal it follows the line it has to finish
        # on and corrects sideways for however far off that line it is.  This
        # is what stops cars parking a few degrees askew, with their nose
        # poking into the bay next door.
        if wp == last and wp > 0 and direction > 0:
            ax, az = path[wp - 1][0], path[wp - 1][1]
            fx, fz = px - ax, pz - az
            length = math.hypot(fx, fz)
            if length > 1e-6:
                fx, fz = fx / length, fz / length
                cross = (x - px) * -fz + (z - pz) * fx
                if abs(cross) < 1.0:
                    line = math.atan2(fx, fz)
                    target = line + max(-0.6, min(0.6, cross * 1.5))
        diff = wrap_pi(target - heading)
        max_turn = math.radians(C.CAR_TURN_RATE) * dt
        heading = wrap_pi(heading + max(-max_turn, min(max_turn, diff)))

        # speed control: ease in and out, slow down for sharp corners, and
        # creep up to a stop line instead of overshooting it
        if hold:
            if kind is not None:
                wanted = min(cruise, max(0.0, (distance - 0.05) * 2.5))
            else:
                wanted = 0.0
        else:
            wanted = cruise
            if abs(diff) > 0.45:
                wanted *= 0.55
            if wp == last:
                wanted = min(wanted, max(0.30, distance * 1.8))
        # the driver stops before changing from reverse to drive
        if wp_direction != last_direction:
            if speed > 0.20:
                wanted = 0.0
            else:
                last_direction = wp_direction
        if speed_cap is not None:
            wanted = min(wanted, speed_cap)
        if wanted > speed:
            speed = min(wanted, speed + C.CAR_ACCEL * dt)
        else:
            speed = max(wanted, speed - C.CAR_BRAKE * dt)
        speed = max(0.0, speed)

        step = speed * dt * direction
        x += math.sin(heading) * step
        z += math.cos(heading) * step
        wheel += math.degrees(step / C.CAR_WHEEL_RADIUS)
        return (x, z, heading, wp, wheel, speed, direction,
                last_direction), False

    def update(self, dt):
        if self.state != "driving":
            return
        pose, arrived = self.advance(self.pose(), dt, self.hold, self.speed_cap)
        self.restore(pose)
        if arrived:
            self.state = "arrived"

    # ----------------------------------------------------------------- draw
    def draw(self, highlighted=False):
        paint = self.color
        glass = (0.07, 0.09, 0.12)

        glPushMatrix()
        glTranslatef(self.x, 0.0, self.z)
        glRotatef(math.degrees(self.heading), 0.0, 1.0, 0.0)

        # soft shadow
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.0, 0.0, 0.0, 0.26)
        glPushMatrix()
        glTranslatef(0.0, 0.02, 0.0)
        glScalef(1.02, 1.0, 2.15)
        draw_disk(1.0, 20)
        glPopMatrix()
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

        # wheels
        set_material((0.06, 0.06, 0.07), specular=(0.1, 0.1, 0.1), shininess=10.0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                glPushMatrix()
                glTranslatef(sx * 0.92, C.CAR_WHEEL_RADIUS, sz * 1.32)
                glRotatef(self.wheel_spin, 1.0, 0.0, 0.0)
                glRotatef(90.0, 0.0, 0.0, 1.0)
                draw_cylinder(C.CAR_WHEEL_RADIUS, 0.26, 16)
                glPopMatrix()

        # body and the glass band of the cabin
        set_material(paint, specular=(0.85, 0.85, 0.9), shininess=72.0)
        draw_box(C.CAR_WIDTH, 0.66, C.CAR_LENGTH, (0.0, 0.68, 0.0))
        set_material(glass, specular=(0.9, 0.9, 0.95), shininess=110.0)
        draw_box(C.CAR_WIDTH - 0.14, 0.36, C.CAR_LENGTH - 1.9, (0.0, 1.19, -0.25))
        # roof
        set_material(paint, specular=(0.85, 0.85, 0.9), shininess=72.0)
        draw_box(C.CAR_WIDTH - 0.10, 0.10, C.CAR_LENGTH - 1.8, (0.0, 1.42, -0.25))

        # lights: headlamps, and brake lights that glow when the car stops
        brake = 1.0 if self.speed < 0.2 else 0.35
        set_material((0.85, 0.86, 0.8), emission=(1.0, 0.95, 0.75), shininess=90.0)
        for sx in (-1, 1):
            draw_box(0.38, 0.16, 0.08, (sx * 0.62, 0.74, C.CAR_LENGTH * 0.5))
        set_material((0.5, 0.05, 0.05), emission=(brake, 0.04, 0.04), shininess=90.0)
        for sx in (-1, 1):
            draw_box(0.34, 0.14, 0.08, (sx * 0.62, 0.78, -C.CAR_LENGTH * 0.5))

        # selection marker
        if highlighted:
            glDisable(GL_LIGHTING)
            glColor4f(0.25, 0.85, 1.0, 0.75)
            glLineWidth(3.0)
            glBegin(GL_LINE_LOOP)
            for i in range(28):
                a = 2.0 * math.pi * i / 28
                glVertex3f(math.cos(a) * 1.9, 0.05, math.sin(a) * 2.7)
            glEnd()
            glEnable(GL_LIGHTING)

        glPopMatrix()
