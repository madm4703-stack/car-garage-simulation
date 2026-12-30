"""Headless check of the simulation: run it hard and measure what happens.

  xvfb-run -s "-screen 0 1280x720x24" python3 simtest.py
"""

import os
import sys

os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "-3000,-3000")

import pygame
from OpenGL.GL import *

import config as C
from geom import separation
from scene import Scene

STEP = 1.0 / 30.0


def open_window():
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    pygame.display.set_mode((C.WINDOW_WIDTH, C.WINDOW_HEIGHT),
                            pygame.OPENGL | pygame.DOUBLEBUF)


def smallest_gap(scene):
    """Signed distance between the closest pair of cars; negative is overlap."""
    best = float("inf")
    for i, a in enumerate(scene.cars):
        for b in scene.cars[i + 1:]:
            best = min(best, separation(a.corners(), b.corners()))
    return best


def under_a_down_arm(scene, car):
    """Measured from the geometry, not from the simulation's own guard."""
    zs = [p[1] for p in car.corners()]
    xs = [p[0] for p in car.corners()]
    for gate in (scene.garage.entry_gate, scene.garage.exit_gate):
        if gate.angle >= C.GATE_OPEN_ANGLE:
            continue
        if not (min(zs) < gate.z < max(zs)):
            continue
        if max(xs) < gate.x - C.GATE_WIDTH * 0.5:
            continue
        if min(xs) > gate.x + C.GATE_WIDTH * 0.5:
            continue
        return True
    return False


def run(scene, seconds, watch=None):
    """Step the scene, checking the two rules on every single frame."""
    worst_gap = 1e9
    arm_hits = 0
    frames = int(seconds / STEP)
    for i in range(frames):
        scene.update(STEP)
        if len(scene.cars) > 1:
            gap = smallest_gap(scene)
            worst_gap = min(worst_gap, gap)
            if gap < 0.0:
                raise SystemExit("OVERLAP at t=%.2f gap=%.3f"
                                 % (scene.time, gap))
        for car in scene.cars:
            if under_a_down_arm(scene, car):
                arm_hits += 1
        if watch is not None:
            watch(scene, i)
    return worst_gap, arm_hits


def main():
    open_window()
    scene = Scene()

    # fill all ten bays, one key press each, exactly as the visitor would
    for _ in range(len(scene.garage.spots)):
        scene.let_in()
    print("cars let in:", len(scene.cars), flush=True)
    gap, hits = run(scene, 240.0, watch=lambda s, i: None)
    parked = [s for s in scene.garage.spots if s.car is not None]
    print("filled: %d/10 parked, worst gap %.2f m, arm hits %d"
          % (len(parked), gap, hits))
    if len(parked) != 10:
        raise SystemExit("FAIL: only %d cars parked" % len(parked))

    # the reported bug: a car is let in while another one is leaving
    scene.send_out(4)                 # spot 5 backs out
    scene.let_in()                    # and a new car arrives at the same time
    gap, hits = run(scene, 60.0)
    print("leave+arrive: worst gap %.2f m, arm hits %d, cars %d"
          % (gap, hits, len(scene.cars)))
    if gap < 0.0 or hits:
        raise SystemExit("FAIL")

    # spot 3 leaves, then two arrivals and a second departure at once
    scene.send_out(2)
    scene.let_in()
    scene.send_out(0)
    gap, hits = run(scene, 90.0)
    print("busy: worst gap %.2f m, arm hits %d, cars %d"
          % (gap, hits, len(scene.cars)))
    if gap < 0.0 or hits:
        raise SystemExit("FAIL")

    # nothing left moving?
    moving = [c for c in scene.cars if c.state == "driving"]
    print("still driving:", len(moving))
    print("OK")
    pygame.quit()


if __name__ == "__main__":
    main()
