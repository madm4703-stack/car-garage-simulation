"""The simulation: lighting, arrivals, the barriers, and who may move where.

Two things keep the cars out of each other's way, and both look at the real
shape of a car rather than at a flag:

* ``space_is_free`` puts the rectangle a car would occupy next to the
  rectangle of every other car and refuses the move if the two share any
  ground.  Every car is checked against every other car, in every direction,
  so an entering car cannot drive through a leaving one and a leaving car
  cannot sweep through the cars parked beside it.
* ``swept_clearance`` replays a car's own path forward for a moment and
  measures how far it can go before its rectangle would touch another car.
  A car eases off for that room and stops in good time, so it never drives
  into anybody and never stops for something that is not really in its way.
* ``under_closed_arm`` refuses any move that would take a car's body across
  a barrier arm that is not fully up, so a down arm really does stop a car.

The garage has a single aisle, so the simulation also lets one car at a time
drive inside it (``self.active``).  That is what stops two cars meeting nose
to nose and waiting for ever: the one that is inside finishes its manoeuvre,
and the other waits at the stop line with the barrier down.
"""

import math
import random

from OpenGL.GL import *
from OpenGL.GLU import gluProject

import config as C
from car import BODY_COLORS, Car, entry_path, exit_path
from garage import Garage
from geom import (far_apart, footprint, gap_between, rectangles_overlap,
                  separation)
from glutils import draw_cylinder, set_material
from hud import draw_floor_text, make_text_texture


class Scene:
    def __init__(self):
        self.garage = Garage()
        self.cars = []
        self.time = 0.0
        self.selected = None
        self.active = None            # the car allowed inside the garage
        self.show_roof = False
        self.paused = False
        self.follow = False
        self.view = 0
        self.camera_target = None
        self.message = ""
        self.message_timer = 0.0
        self._labels = {}
        self.setup_lighting()

    # -------------------------------------------------------------- lighting
    def setup_lighting(self):
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.30, 0.31, 0.35, 1.0))

        # the sun, far away in a fixed direction
        glLightfv(GL_LIGHT0, GL_POSITION, (14.0, 26.0, 16.0, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.80, 0.78, 0.72, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.20, 0.21, 0.24, 1.0))

        # lamps under the roof of the garage
        lamps = ((GL_LIGHT1, -8.0), (GL_LIGHT2, -17.0))
        for light, z in lamps:
            glLightfv(light, GL_POSITION, (0.0, 3.6, z, 1.0))
            glLightfv(light, GL_DIFFUSE, (0.22, 0.22, 0.20, 1.0))
            glLightfv(light, GL_AMBIENT, (0.04, 0.04, 0.04, 1.0))
            glLightf(light, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(light, GL_LINEAR_ATTENUATION, 0.02)
            glEnable(light)

        glEnable(GL_LIGHT0)
        glEnable(GL_NORMALIZE)
        glShadeModel(GL_SMOOTH)

        glEnable(GL_FOG)
        glFogf(GL_FOG_MODE, GL_LINEAR)
        glFogf(GL_FOG_START, 70.0)
        glFogf(GL_FOG_END, 165.0)
        glFogfv(GL_FOG_COLOR, (0.62, 0.72, 0.85, 1.0))

    # ------------------------------------------------------------ simulation
    def say(self, text, seconds=2.6):
        """Short line for the bottom of the HUD."""
        self.message = text
        self.message_timer = seconds

    def free_spot(self):
        for spot in self.garage.spots:
            if spot.car is None:
                return spot
        return None

    def road_queue(self):
        """Cars already waiting on the road behind the gate."""
        return [car.z for car in self.cars
                if car.intent == "enter" and car.z > C.ROAD_END_Z - C.CAR_LENGTH]

    def let_in(self):
        """The visitor presses a key, so one more car arrives at the barrier."""
        spot = self.free_spot()
        if spot is None:
            self.say("Garage is full - all 10 spots are taken")
            return None
        # queue behind the last car already on the road, never on top of it:
        # counting cars and multiplying by the spacing put a new car in the
        # same place as one that had moved up, and two cars that overlap can
        # never drive apart again
        queued = self.road_queue()
        start = max(queued) + C.ROAD_SPACING if queued else C.ROAD_END_Z
        path = entry_path(spot, start)
        car = Car(random.choice(BODY_COLORS), path, "enter",
                  commit_at=self._gate_index(path, "in"))
        car.spot = spot
        spot.car = car
        self.cars.append(car)
        self.say("A car is arriving - it will park in spot %d" % spot.number)
        return car

    @staticmethod
    def _gate_index(path, kind):
        for i, wp in enumerate(path):
            if wp[2] == kind:
                return i
        return 0

    def send_out(self, index):
        """Make the car parked in spot ``index`` (0-based) drive away."""
        if not 0 <= index < len(self.garage.spots):
            return False
        spot = self.garage.spots[index]
        car = spot.car
        if car is None:
            self.say("Spot %d is empty" % spot.number)
            return False
        if car.state != "parked":
            self.say("The car in spot %d is already on its way" % spot.number)
            return False
        car.path = exit_path(spot)
        car.wp = 0
        car.commit_at = 0
        car.state = "driving"
        car.intent = "exit"
        car.speed = 0.0
        car.started = False
        self.selected = car
        self.say("Spot %d is leaving - it backs out the way it came in" % spot.number)
        return True

    # ------------------------------------------------------- who may drive
    def gate_of(self, kind):
        return self.garage.entry_gate if kind == "in" else self.garage.exit_gate

    def space_is_free(self, car, x, z, heading):
        """True when no other car would share the ground this pose covers."""
        box = None
        for other in self.cars:
            if other is car:
                continue
            if far_apart(x, z, other.x, other.z, C.CAR_MARGIN):
                continue
            if box is None:
                box = footprint(x, z, heading, C.CAR_MARGIN * 0.5)
            if rectangles_overlap(box, other.corners(C.CAR_MARGIN * 0.5)):
                return False
        return True

    def swept_clearance(self, car, horizon=C.CAR_LOOKAHEAD, step=1.0 / 15.0):
        """How far the car can drive along the path it is really on before
        its own rectangle would touch another car.

        The car's own steering, speed and waypoints are replayed forward, so a
        car swinging into its bay is judged by where it is actually going.  An
        earlier version pushed a whole car-sized box straight ahead of the
        nose instead, which caught the car parked in the next bay half way
        through the turn: the car stopped for good and everything behind it
        queued behind a car that never moved, so the last bays never filled.
        """
        pose = car.pose()
        travelled = 0.0
        t = 0.0
        while t < horizon - 1e-9:
            before = pose
            pose, arrived = car.advance(pose, step, False)
            if arrived:
                return float("inf")
            travelled += math.hypot(pose[0] - before[0], pose[1] - before[1])
            if not self.space_is_free(car, pose[0], pose[1], pose[2]):
                return travelled
            t += step
        return float("inf")

    def under_closed_arm(self, car):
        """True when this pose would put the car under a barrier that is down."""
        for kind, gate in (("in", self.garage.entry_gate),
                           ("out", self.garage.exit_gate)):
            if gate.is_open:
                continue
            if abs(car.x - gate.x) > C.GATE_WIDTH * 0.5 + 1.2:
                continue
            if kind == "in":
                if car.z < gate.z - 0.2:
                    continue          # already through, the arm is behind it
                if car.nose_z() < gate.z + C.ARM_BLOCK_GAP:
                    return True
            else:
                if car.z > gate.z + 0.2:
                    continue
                if car.tail_z() > gate.z - C.ARM_BLOCK_GAP:
                    return True
        return False

    def clearance_to_others(self, car, x, z, heading):
        """Signed gap between this pose and the nearest other car."""
        box = footprint(x, z, heading)
        best = float("inf")
        for other in self.cars:
            if other is car:
                continue
            if far_apart(x, z, other.x, other.z):
                continue
            best = min(best, separation(box, other.corners()))
        return best

    def release_active(self):
        """The aisle is free again once its car is parked, or has driven out
        through the exit barrier and is on its way down the road."""
        car = self.active
        if car is None:
            return
        if car not in self.cars or car.state == "parked":
            self.active = None
        elif car.intent == "exit" and car.z > C.GATE_Z + 2.0:
            self.active = None

    def grant_active(self):
        """Let exactly one waiting car into the aisle, leaving cars first."""
        if self.active is not None:
            return
        waiting = [car for car in self.cars
                   if car.state == "driving" and not car.started
                   and car.at_commit_point()]
        if not waiting:
            return
        waiting.sort(key=lambda car: (car.intent != "exit", -car.wait))
        self.active = waiting[0]
        self.active.started = True
        if self.active.intent == "exit":
            self.say("Spot %d has the aisle - it is backing out"
                     % self.active.spot.number)
        else:
            self.say("Spot %d is free - the barrier is going up"
                     % self.active.spot.number)

    def needs_barrier(self, car, kind):
        """True while the car is coming up to, or still driving under, a gate.

        This is measured from where the car really is, so the arm stays up
        until the whole car has driven past it and only then comes down.
        """
        gate = self.gate_of(kind)
        if car.state != "driving" or not car.started:
            return False
        if abs(car.x - gate.x) > C.GATE_WIDTH * 0.5 + 1.2:
            return False
        if kind == "in":
            return (car.intent == "enter"
                    and gate.z - 2.6 < car.z < gate.z + C.GATE_ASK_DISTANCE)
        return (car.intent == "exit"
                and gate.z - C.GATE_ASK_DISTANCE < car.z < gate.z + 2.6)

    def aim_barriers(self):
        """A barrier goes up for the car that is about to drive under it."""
        for kind, gate in (("in", self.garage.entry_gate),
                           ("out", self.garage.exit_gate)):
            if any(self.needs_barrier(car, kind) for car in self.cars):
                gate.open()
            else:
                gate.close()

    def plan_cars(self, dt):
        """Work out, for every car, whether it may move this frame."""
        for car in self.cars:
            car.hold = False
            car.speed_cap = None
            if car.state != "driving":
                continue
            if not car.started and car.at_commit_point():
                car.wait += dt
                car.hold = True
                continue
            car.wait = 0.0
            kind = car.next_gate()
            if (kind is not None and car.distance_to_waypoint() < 1.6
                    and not self.gate_of(kind).is_open):
                car.hold = True          # the arm is still coming up
                continue
            room = self.swept_clearance(car)
            stopping = car.speed * car.speed / (2.0 * C.CAR_BRAKE)
            if room <= stopping + C.CAR_STOP_MARGIN:
                car.hold = True          # it cannot stop in time: stop now
            elif room < stopping + C.CAR_SLOW_GAP:
                car.speed_cap = math.sqrt(2.0 * C.CAR_BRAKE *
                                          (room - C.CAR_STOP_MARGIN))

    def drive(self, dt):
        """Move the cars one after another, each checked against the others."""
        for car in self.cars:
            if car.state != "driving":
                continue
            before = car.pose()
            was = self.clearance_to_others(car, before[0], before[1], before[2])
            car.update(dt)
            if car.state != "driving":
                continue
            now = self.clearance_to_others(car, car.x, car.z, car.heading)
            # a move is refused when it would bring the car closer to another
            # one while they are already inside the safety gap; a car that is
            # somehow already touching another is still allowed to drive away
            too_close = now < C.CAR_MARGIN and now < was
            if self.under_closed_arm(car) or too_close:
                car.restore(before)
                car.speed = 0.0
                car.blocked = True
            else:
                car.blocked = False

    def update(self, dt):
        self.time += dt
        if self.message_timer > 0.0:
            self.message_timer = max(0.0, self.message_timer - dt)

        self.release_active()
        self.grant_active()
        self.aim_barriers()
        self.plan_cars(dt)
        self.drive(dt)
        self.garage.entry_gate.update(dt)
        self.garage.exit_gate.update(dt)
        self.retire()

        if self.follow and self.selected is not None:
            self.camera_target = (self.selected.x, self.selected.z)
        else:
            self.camera_target = None

    def retire(self):
        for car in list(self.cars):
            if car.state != "arrived":
                continue
            if car.intent == "enter":
                car.state = "parked"
                car.speed = 0.0
                if all(spot.car is not None and spot.car.state == "parked"
                       for spot in self.garage.spots):
                    self.say("All ten spots are taken now", 3.2)
            else:
                if car.spot is not None:
                    car.spot.car = None
                if car is self.selected:
                    self.selected = None
                self.cars.remove(car)

    # ------------------------------------------------------------ measuring
    def min_gap(self):
        """Smallest distance between any two cars in the scene right now."""
        best = float("inf")
        for i, a in enumerate(self.cars):
            for b in self.cars[i + 1:]:
                best = min(best, gap_between(a.corners(), b.corners()))
        return best

    # --------------------------------------------------------------- picking
    def pick(self, mouse_x, mouse_y):
        """Return the car nearest to a screen point, or None."""
        best, best_distance = None, 70.0
        for car in self.cars:
            sx, sy = car.screen
            distance = math.hypot(sx - mouse_x, sy - mouse_y)
            if distance < best_distance:
                best, best_distance = car, distance
        return best

    # ---------------------------------------------------------------- drawing
    def draw_sky(self):
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(-1.0, 1.0, -1.0, 1.0, -1.0, 1.0)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glBegin(GL_QUADS)
        glColor3f(0.78, 0.87, 0.96)
        glVertex2f(-1.0, 1.0)
        glVertex2f(1.0, 1.0)
        glColor3f(0.42, 0.62, 0.86)
        glVertex2f(1.0, -1.0)
        glVertex2f(-1.0, -1.0)
        glEnd()
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def _spot_labels(self):
        if not self._labels:
            for spot in self.garage.spots:
                self._labels[spot.number] = make_text_texture(
                    str(spot.number), 96, (255, 255, 255))
        return self._labels

    def draw_spot_labels(self):
        labels = self._spot_labels()
        for spot in self.garage.spots:
            texture, width, height = labels[spot.number]
            x = spot.side * (C.AISLE_HALF_WIDTH - 1.0)
            spin = 90.0 if spot.side < 0 else -90.0
            draw_floor_text(texture, width, height, x, spot.z,
                            scale=0.018, spin=spin)

    def draw_tree(self, x, z):
        set_material((0.35, 0.24, 0.14), shininess=8.0)
        glPushMatrix()
        glTranslatef(x, 0.0, z)
        draw_cylinder(0.18, 2.0, 10)
        glTranslatef(0.0, 2.6, 0.0)
        set_material((0.13, 0.42, 0.18), shininess=12.0)
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(0.0, 1.5, 0.0)
        for i in range(19):
            angle = 2.0 * math.pi * i / 18.0
            glNormal3f(math.cos(angle), 0.6, math.sin(angle))
            glVertex3f(math.cos(angle) * 1.35, -0.3, math.sin(angle) * 1.35)
        glEnd()
        glPopMatrix()

    def draw_world(self):
        self.garage.draw_floor()
        self.draw_spot_labels()
        self.garage.draw_walls(self.show_roof)
        self.garage.draw_signs()
        self.garage.draw_gates()
        for car in self.cars:
            car.draw(highlighted=car is self.selected)
        for x, z in ((-16.0, 5.0), (-16.0, 15.0), (16.0, 5.0), (16.0, 15.0)):
            self.draw_tree(x, z)

        # remember where each car is on screen so the mouse can pick it
        modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
        projection = glGetDoublev(GL_PROJECTION_MATRIX)
        viewport = glGetIntegerv(GL_VIEWPORT)
        for car in self.cars:
            sx, sy, _ = gluProject(car.x, 0.8, car.z, modelview, projection, viewport)
            car.screen = (sx, sy)

    def draw_hud(self, hud):
        parked = sum(1 for car in self.cars if car.state == "parked")
        coming = sum(1 for car in self.cars
                     if car.intent == "enter" and car.state != "parked")
        outside = sum(1 for car in self.cars
                      if car.intent == "enter" and car.state == "driving"
                      and car.z > C.GATE_Z + 3.0)
        leaving = sum(1 for car in self.cars
                      if car.intent == "exit" and car.state == "driving")
        top = hud.height - 26
        hud.panel(8, top - 122, 760, 152)
        hud.text("Car Garage Simulation", 18, top, (255, 255, 255))
        hud.text("Parked: %d / %d    coming in: %d (%d still on the road)    leaving: %d"
                 % (parked, len(self.garage.spots), coming, outside, leaving),
                 18, top - 28, (255, 255, 255))
        if self.message_timer > 0.0 and self.message:
            hud.text(self.message, 18, top - 56, (255, 235, 140))
        hud.text("N or ENTER: let a car in   |   1 - 0: the car in that spot leaves"
                 "   |   click a car", 18, top - 96, (238, 238, 238), small=True)
        hud.text("drag: orbit   wheel: zoom   V: view   F: follow   R: roof   "
                 "SPACE: pause   ESC: quit", 18, top - 116,
                 (214, 214, 214), small=True)
