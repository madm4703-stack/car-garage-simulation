"""Proof for the ten-car run: admit ten cars and check every single frame.

  xvfb-run -s "-screen 0 1280x720x24" python3 proof_ten.py

It presses "let a car in" ten times, one second apart, the way a visitor
would, then runs the simulation at 60 frames a second until all ten bays are
full.  On every frame it measures, independently of the simulation's own
checks:

  * the smallest distance between any two cars (a negative number would mean
    two cars share ground),
  * whether any car's body is across a barrier arm that is not fully up.

It writes the numbers, a per-second timeline and the screenshots into proof/.
"""

import csv
import json
import math
import os
import shutil

os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "-3000,-3000")

import pygame
from OpenGL.GL import *

import config as C
from camera import OrbitCamera
from geom import separation
from hud import Hud
from scene import Scene

STEP = 1.0 / 60.0
OUT = "proof"
PRESS_EVERY = 1.0


def open_window(width, height):
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    pygame.display.set_mode((width, height), pygame.OPENGL | pygame.DOUBLEBUF)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glClearColor(0.55, 0.68, 0.85, 1.0)


def draw(scene, camera, hud, width, height):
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


def look(camera, target, distance, yaw, pitch):
    camera.target = list(target)
    camera.distance = distance
    camera.yaw = math.radians(yaw)
    camera.pitch = math.radians(pitch)


def smallest_gap(scene):
    """Smallest distance between any two cars; negative means they overlap."""
    best = float("inf")
    for i, a in enumerate(scene.cars):
        for b in scene.cars[i + 1:]:
            best = min(best, separation(a.corners(), b.corners()))
    return best


def arm_breaches(scene):
    """Cars whose body is across an arm that is not fully up."""
    hits = []
    for car in scene.cars:
        zs = [p[1] for p in car.corners()]
        xs = [p[0] for p in car.corners()]
        for name, gate in (("entry", scene.garage.entry_gate),
                           ("exit", scene.garage.exit_gate)):
            if gate.angle >= C.GATE_OPEN_ANGLE:
                continue
            if not (min(zs) < gate.z < max(zs)):
                continue
            if max(xs) < gate.x - C.GATE_WIDTH * 0.5:
                continue
            if min(xs) > gate.x + C.GATE_WIDTH * 0.5:
                continue
            hits.append((car.spot.number, name, round(gate.angle, 1)))
    return hits


def parked_count(scene):
    return sum(1 for s in scene.garage.spots
               if s.car is not None and s.car.state == "parked")


def main():
    width, height = C.WINDOW_WIDTH, C.WINDOW_HEIGHT
    open_window(width, height)
    if not os.path.isdir(OUT):
        os.makedirs(OUT)

    scene = Scene()
    camera = OrbitCamera()
    hud = Hud(width, height)
    look(camera, (0.0, 1.0, -8.0), 40.0, 16.0, 34.0)

    rows = []                  # one line per second
    park_frames = []           # a picture each time one more car is parked
    parked_before = 0
    presses = 0
    next_press = 0.5
    t = 0.0
    frames = 0
    worst_gap = float("inf")
    worst_gap_at = 0.0
    frames_inside_margin = 0
    breaches = []
    arm_min_while_crossing = 999.0
    next_row = 0.0
    granted = {}
    parked_at = {}

    while t < 240.0:
        if presses < 10 and t >= next_press:
            scene.let_in()
            presses += 1
            next_press += PRESS_EVERY

        scene.update(STEP)
        t += STEP
        frames += 1

        gap = smallest_gap(scene)
        if gap < worst_gap:
            worst_gap, worst_gap_at = gap, t
        if gap < C.CAR_MARGIN:
            frames_inside_margin += 1
        for hit in arm_breaches(scene):
            breaches.append((round(t, 2), hit))
        for car in scene.cars:
            if car.started and car.spot.number not in granted:
                granted[car.spot.number] = t
            if car.state == "parked" and car.spot.number not in parked_at:
                parked_at[car.spot.number] = t

        parked = parked_count(scene)
        if parked > parked_before:
            parked_before = parked
            look(camera, (0.0, 1.2, -11.0), 34.0, 18.0, 40.0)
            draw(scene, camera, hud, width, height)
            path = os.path.join(OUT, "ten-cars-park-%02d.png" % parked)
            grab(path, width, height)
            park_frames.append(path)

        if t >= next_row:
            next_row += 1.0
            rows.append({
                "t": round(t, 1),
                "parked": parked,
                "driving": len(scene.cars) - parked,
                "on_the_road": sum(1 for c in scene.cars
                                   if c.intent == "enter" and c.z > 12.0),
                "min_gap": round(gap, 3),
                "entry_arm": round(scene.garage.entry_gate.angle, 1),
                "exit_arm": round(scene.garage.exit_gate.angle, 1),
            })

        if parked == 10:
            break

    # ---- the final state ---------------------------------------------------
    look(camera, (0.0, 1.2, -11.0), 34.0, 18.0, 40.0)
    draw(scene, camera, hud, width, height)
    grab(os.path.join(OUT, "ten-cars-final-overview.png"), width, height)
    look(camera, (0.0, 0.0, -13.0), 42.0, 0.0, 78.0)
    draw(scene, camera, hud, width, height)
    grab(os.path.join(OUT, "ten-cars-final-top.png"), width, height)

    spots = []
    for spot in scene.garage.spots:
        car = spot.car
        spots.append({
            "spot": spot.number,
            "bay_x": round(spot.x, 2),
            "bay_z": round(spot.z, 2),
            "car_x": round(car.x, 2) if car else None,
            "car_z": round(car.z, 2) if car else None,
            "heading_deg": round(math.degrees(car.heading) % 360, 1) if car else None,
            "state": car.state if car else None,
        })

    summary = {
        "cars_admitted": presses,
        "bays_filled": parked_count(scene),
        "simulation_seconds": round(t, 1),
        "frames_checked": frames,
        "smallest_gap_between_two_cars_m": round(worst_gap, 3),
        "smallest_gap_at_s": round(worst_gap_at, 1),
        "safety_margin_m": C.CAR_MARGIN,
        "frames_where_any_two_cars_were_closer_than_the_margin": frames_inside_margin,
        "frames_with_a_car_under_a_closed_arm": len(breaches),
        "cars_under_a_closed_arm": breaches[:10],
        "seconds_inside_per_car": {
            str(n): round(parked_at[n] - granted[n], 1)
            for n in sorted(parked_at) if n in granted},
        "spots": spots,
    }

    with open(os.path.join(OUT, "ten-cars-report.json"), "w") as handle:
        json.dump(summary, handle, indent=2)
    with open(os.path.join(OUT, "ten-cars-timeline.csv"), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("cars admitted:            %d" % presses, flush=True)
    print("bays filled:              %d / 10" % parked_count(scene), flush=True)
    print("simulated seconds:        %.1f" % t, flush=True)
    print("frames checked:           %d" % frames, flush=True)
    print("smallest gap between cars %.3f m at t=%.1f (margin %.2f m)"
          % (worst_gap, worst_gap_at, C.CAR_MARGIN), flush=True)
    print("frames inside the margin: %d" % frames_inside_margin, flush=True)
    print("cars under a closed arm:  %d" % len(breaches), flush=True)
    print("seconds from gate to bay: %s"
          % {n: round(parked_at[n] - granted[n], 1)
             for n in sorted(parked_at) if n in granted}, flush=True)
    for spot in spots:
        print("  spot %2d: car at (%.2f, %.2f) heading %.1f deg, bay (%.2f, %.2f)"
              % (spot["spot"], spot["car_x"], spot["car_z"], spot["heading_deg"],
                 spot["bay_x"], spot["bay_z"]), flush=True)
    print("screenshots: %d park frames + final overview + top" % len(park_frames),
          flush=True)
    pygame.quit()


if __name__ == "__main__":
    main()
