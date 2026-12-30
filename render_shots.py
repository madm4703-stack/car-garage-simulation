"""Save pictures of the simulation without sitting in front of it.

Useful for the project report:  python render_shots.py

It fills the garage, takes the four standard camera views, then follows the
car in spot 5 as it backs out while a new car is let in, and saves the
moments that matter: the car backing out of its bay, the new car waiting at
the closed barrier, the two cars side by side at the two barriers, and the
car driving through an open barrier.
"""

import argparse
import math
import os

os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "-3000,-3000")

import pygame
from OpenGL.GL import *

import config as C
from camera import OrbitCamera
from hud import Hud
from scene import Scene

STEP = 1.0 / 30.0


def render(scene, camera, hud, width, height):
    glViewport(0, 0, width, height)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    scene.draw_sky()
    camera.apply(width, height)
    scene.draw_world()
    hud.begin()
    scene.draw_hud(hud)
    hud.end()


def grab(path, width, height):
    glPixelStorei(GL_PACK_ALIGNMENT, 1)
    data = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    surface = pygame.image.fromstring(data, (width, height), "RGBA", True)
    pygame.image.save(surface, path)
    print("saved", path, flush=True)


def step(scene, seconds):
    for _ in range(max(1, int(round(seconds / STEP)))):
        scene.update(STEP)


def step_until(scene, condition, limit=60.0):
    """Advance the simulation until ``condition()`` is true (or give up)."""
    for _ in range(int(limit / STEP)):
        scene.update(STEP)
        if condition():
            return True
    return False


def look(camera, target, distance, yaw, pitch):
    camera.target = list(target)
    camera.distance = distance
    camera.yaw = math.radians(yaw)
    camera.pitch = math.radians(pitch)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="shots", help="output folder")
    args = parser.parse_args()

    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    width, height = C.WINDOW_WIDTH, C.WINDOW_HEIGHT
    pygame.display.set_mode((width, height), pygame.OPENGL | pygame.DOUBLEBUF)
    pygame.display.set_caption(C.WINDOW_TITLE)

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glClearColor(0.55, 0.68, 0.85, 1.0)

    scene = Scene()
    camera = OrbitCamera()
    hud = Hud(width, height)
    os.makedirs(args.out, exist_ok=True)
    shot = lambda name: (render(scene, camera, hud, width, height),
                         grab(os.path.join(args.out, name + ".png"), width, height))

    # fill nine bays: one key press per car, as the visitor would do it
    for _ in range(9):
        scene.let_in()
    step_until(scene, lambda: sum(1 for s in scene.garage.spots if s.car) == 9
               and all(s.car is None or s.car.state == "parked"
                       for s in scene.garage.spots), limit=200.0)

    for view, name in enumerate(("overview", "entrance", "inside", "top")):
        camera.preset(view)
        shot(name)

    # ---- spot 5 backs out while a new car is let in ------------------------
    scene.send_out(4)
    arriving = scene.let_in()
    leaving = scene.selected

    # 1. half way out of its bay, still reversing along its own centre line
    step_until(scene, lambda: leaving.x > -4.4)
    look(camera, (leaving.x + 1.2, 0.4, leaving.z + 0.8), 17.0, 24.0, 62.0)
    shot("backing-out")
    print("  backing out: car at (%.2f, %.2f) heading %.0f"
          % (leaving.x, leaving.z, math.degrees(leaving.heading)), flush=True)

    # 2. nose swinging round in the middle of the aisle, clear of every bay
    step_until(scene, lambda: leaving.heading > math.radians(-45.0))
    look(camera, (leaving.x, 0.4, leaving.z + 0.8), 19.0, 10.0, 58.0)
    shot("swing-round")
    print("  swinging round: car at (%.2f, %.2f) heading %.0f"
          % (leaving.x, leaving.z, math.degrees(leaving.heading)), flush=True)

    # 3. the arriving car stops at the barrier, which is still down
    step_until(scene, lambda: arriving.distance_to_waypoint() < 0.3
               and arriving.speed < 0.05)
    look(camera, (0.0, 1.0, -4.0), 27.0, 12.0, 36.0)
    shot("waiting-at-closed-barrier")
    print("  waiting: arriving car z=%.2f, entry arm angle %.0f"
          % (arriving.z, scene.garage.entry_gate.angle), flush=True)

    # 3b. the same moment from the side: the nose is short of the down arm
    look(camera, (-2.0, 1.1, 2.4), 12.0, 78.0, 14.0)
    shot("barrier-closeup")
    print("  close-up: car nose z=%.2f, arm at z=%.2f, arm angle %.0f"
          % (arriving.nose_z(), C.GATE_Z,
             scene.garage.entry_gate.angle), flush=True)

    # 4. the leaving car reaches its own barrier while the other one waits
    step_until(scene, lambda: leaving.z > C.EXIT_STOP_Z + 0.6)
    look(camera, (1.0, 1.0, 0.5), 24.0, 16.0, 30.0)
    shot("two-cars-at-the-gates")
    print("  two gates: arriving car z=%.2f, leaving car z=%.2f, exit arm %.0f"
          % (arriving.z, leaving.z, scene.garage.exit_gate.angle), flush=True)

    # 5. the leaving car is through, the arriving car drives in behind it
    step_until(scene, lambda: arriving.z < C.GATE_Z - 1.2)
    look(camera, (0.0, 1.0, -1.0), 27.0, 14.0, 34.0)
    shot("entering")

    # 6. the arriving car parked in its own bay
    step_until(scene, lambda: arriving.state == "parked", limit=40.0)
    look(camera, (0.0, 1.0, -10.0), 30.0, 20.0, 44.0)
    shot("parked")
    print("  parked in spot %d" % arriving.spot.number, flush=True)
    print("  smallest gap between any two cars: %.2f m" % scene.min_gap(), flush=True)

    pygame.quit()


if __name__ == "__main__":
    main()
