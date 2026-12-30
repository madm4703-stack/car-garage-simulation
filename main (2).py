"""Entry point: open the window and run the simulation loop.

Run with:  python main.py
"""

import pygame
from OpenGL.GL import *

import config as C
from camera import OrbitCamera
from hud import Hud
from scene import Scene


def main():
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
    pygame.display.set_mode((C.WINDOW_WIDTH, C.WINDOW_HEIGHT),
                            pygame.OPENGL | pygame.DOUBLEBUF)
    pygame.display.set_caption(C.WINDOW_TITLE)

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glClearColor(0.55, 0.68, 0.85, 1.0)

    scene = Scene()
    camera = OrbitCamera()
    hud = Hud(C.WINDOW_WIDTH, C.WINDOW_HEIGHT)
    clock = pygame.time.Clock()

    dragging = False
    drag_distance = 0.0
    show_hud = True
    running = True

    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    scene.send_out(event.key - pygame.K_1)
                elif pygame.K_KP1 <= event.key <= pygame.K_KP9:
                    scene.send_out(event.key - pygame.K_KP1)
                elif event.key in (pygame.K_0, pygame.K_KP0):
                    scene.send_out(9)
                elif event.key in (pygame.K_n, pygame.K_RETURN, pygame.K_KP_ENTER):
                    scene.let_in()
                elif event.key == pygame.K_SPACE:
                    scene.paused = not scene.paused
                elif event.key == pygame.K_r:
                    scene.show_roof = not scene.show_roof
                elif event.key == pygame.K_f:
                    scene.follow = not scene.follow
                elif event.key == pygame.K_v:
                    scene.view = (scene.view + 1) % 4
                    camera.preset(scene.view)
                elif event.key == pygame.K_h:
                    show_hud = not show_hud

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    dragging = True
                    drag_distance = 0.0
                elif event.button == 4:
                    camera.zoom(0.92)
                elif event.button == 5:
                    camera.zoom(1.08)

            elif event.type == pygame.MOUSEMOTION and dragging:
                dx, dy = event.rel
                drag_distance += abs(dx) + abs(dy)
                camera.orbit(-dx * 0.006, dy * 0.006)

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
                if drag_distance < 5.0:
                    car = scene.pick(event.pos[0], C.WINDOW_HEIGHT - event.pos[1])
                    if car is not None and car.spot is not None:
                        scene.send_out(car.spot.number - 1)

        if not scene.paused:
            scene.update(dt)

        if scene.follow and scene.camera_target is not None:
            camera.follow(*scene.camera_target)

        glViewport(0, 0, C.WINDOW_WIDTH, C.WINDOW_HEIGHT)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        scene.draw_sky()
        camera.apply(C.WINDOW_WIDTH, C.WINDOW_HEIGHT)
        scene.draw_world()

        if show_hud:
            hud.begin()
            scene.draw_hud(hud)
            hud.end()

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
