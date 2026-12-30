"""Record the proof: a car is let in while another car is leaving.

  xvfb-run -s "-screen 0 1280x720x24" python3 render_proof.py

Writes an MP4 and a numbered set of frames into proof/, and prints what the
two safety rules measured over every single frame of the run.
"""

import math
import os
import shutil
import subprocess

os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "-3000,-3000")

import pygame
from OpenGL.GL import *

import config as C
from camera import OrbitCamera
from hud import Hud
from scene import Scene

STEP = 1.0 / 30.0
CAPTURE_EVERY = 2            # 15 frames per second of video
FFMPEG = "/opt/instinct/media/bin/ffmpeg"
OUT = "proof"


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


def main():
    width, height = 960, 540          # the video is 960 wide anyway
    open_window(width, height)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    scene = Scene()
    camera = OrbitCamera()
    hud = Hud(width, height)
    look(camera, (0.0, 1.0, -1.0), 34.0, 15.0, 38.0)

    # ---- nine cars in, so there is room for one more -----------------------
    for _ in range(9):
        scene.let_in()
    for _ in range(int(200.0 / STEP)):
        scene.update(STEP)
    print("garage filled: %d/10"
          % sum(1 for s in scene.garage.spots if s.car is not None), flush=True)

    # ---- the scenario the report is about ----------------------------------
    # spot 5 backs out, and at the same moment a new car is let in
    scene.send_out(4)
    arriving = scene.let_in()
    leaving = scene.selected
    if arriving is None:
        raise SystemExit("no free spot for the arriving car")

    frames = []
    worst_gap = 1e9
    arm_breaches = 0
    contact_frames = 0
    wait_frame = None
    crossing_frame = None
    overlap_of_paths = None
    t = 0.0
    total = 42.0
    step = 0
    while t < total:
        scene.update(STEP)
        t += STEP
        step += 1
        gap = scene.min_gap()
        if scene.cars:
            worst_gap = min(worst_gap, gap)
        if gap <= 0.0:
            contact_frames += 1
        for car in scene.cars:
            if scene.under_closed_arm(car):
                arm_breaches += 1

        entry = scene.garage.entry_gate
        # the arriving car stopped at the barrier while the arm is still down
        if wait_frame is None and arriving in scene.cars:
            if (arriving.distance_to_waypoint() < 0.6 and arriving.speed < 0.05
                    and not entry.is_open):
                wait_frame = len(frames)
        # both cars driving inside the garage at the same time
        if crossing_frame is None and arriving.z < C.GATE_Z - 0.5:
            crossing_frame = len(frames)

        if step % CAPTURE_EVERY:
            continue
        path = os.path.join(OUT, "frame-%03d.png" % len(frames))
        draw(scene, camera, hud, width, height)
        grab(path, width, height)
        frames.append(path)

    print("frames: %d, worst gap %.2f m, frames with contact: %d, "
          "closed-arm breaches: %d" % (len(frames), worst_gap,
                                       contact_frames, arm_breaches), flush=True)
    print("barrier-wait frame:", wait_frame,
          " both-in-garage frame:", crossing_frame, flush=True)

    for name, index in (("waiting-at-closed-barrier", wait_frame),
                        ("both-cars-in-the-garage", crossing_frame)):
        if index is None:
            continue
        shutil.copy(frames[index], os.path.join(OUT, "key-%s.png" % name))
        print("key frame %s = frame %d" % (name, index), flush=True)

    video = os.path.join(OUT, "proof-entering-while-leaving.mp4")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate",
                    str(int(round(1.0 / (STEP * CAPTURE_EVERY)))),
                    "-i", os.path.join(OUT, "frame-%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-vf", "scale=960:-2", video], check=True)
    print("video:", video, flush=True)
    pygame.quit()


if __name__ == "__main__":
    main()
