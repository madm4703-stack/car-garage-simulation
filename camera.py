"""Orbit camera: the eye always looks at a target point and moves on a sphere
around it, so the mouse can circle the whole garage."""

import math

from OpenGL.GL import *
from OpenGL.GLU import gluLookAt, gluPerspective


class OrbitCamera:
    def __init__(self, target=(0.0, 1.5, -8.0), distance=44.0,
                 yaw=math.radians(28.0), pitch=math.radians(22.0)):
        self.target = list(target)
        self.distance = distance
        self.yaw = yaw
        self.pitch = pitch
        self.fov = 50.0

    def orbit(self, dyaw, dpitch):
        self.yaw += dyaw
        self.pitch = max(math.radians(3.0), min(math.radians(85.0),
                                                self.pitch + dpitch))

    def zoom(self, factor):
        self.distance = max(9.0, min(95.0, self.distance * factor))

    def eye(self):
        cp = math.cos(self.pitch)
        return (self.target[0] + self.distance * cp * math.sin(self.yaw),
                self.target[1] + self.distance * math.sin(self.pitch),
                self.target[2] + self.distance * cp * math.cos(self.yaw))

    def follow(self, x, z, smooth=0.08):
        """Ease the target towards a point (used to follow a chosen car)."""
        self.target[0] += (x - self.target[0]) * smooth
        self.target[2] += (z - self.target[2]) * smooth

    def apply(self, width, height):
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.fov, max(1.0, width / float(height)), 0.5, 260.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        ex, ey, ez = self.eye()
        gluLookAt(ex, ey, ez, self.target[0], self.target[1], self.target[2],
                  0.0, 1.0, 0.0)

    # A few ready-made viewpoints, cycled with the V key.
    def preset(self, index):
        views = [
            ((0.0, 1.0, -9.0), 44.0, math.radians(14.0), math.radians(30.0)),
            ((0.0, 1.2, -1.0), 25.0, math.radians(2.0), math.radians(11.0)),
            ((0.0, 1.0, -12.0), 34.0, math.radians(-28.0), math.radians(26.0)),
            ((0.0, 0.0, -11.0), 50.0, math.radians(24.0), math.radians(78.0)),
        ]
        target, distance, yaw, pitch = views[index % len(views)]
        self.target = list(target)
        self.distance = distance
        self.yaw = yaw
        self.pitch = pitch
