"""Small helpers that draw the simple solids the whole scene is built from.

Everything is plain fixed-function OpenGL (glBegin / glEnd), which is what a
computer-graphics course project is expected to use: every object in the scene
is a box, a cylinder, a disk or a quad with its own normals, so the lighting
model in the OpenGL pipeline does all the shading.
"""

import math

from OpenGL.GL import *


def set_material(color, specular=(0.30, 0.30, 0.30), shininess=40.0,
                 emission=(0.0, 0.0, 0.0), alpha=1.0):
    """Set the current material: diffuse/ambient colour, highlight, glow."""
    glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE,
                 (color[0], color[1], color[2], alpha))
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR,
                 (specular[0], specular[1], specular[2], 1.0))
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION,
                 (emission[0], emission[1], emission[2], 1.0))
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, shininess)


def draw_box(w, h, d, center=(0.0, 0.0, 0.0)):
    """Axis-aligned box of size w (x) by h (y) by d (z)."""
    x, y, z = center
    x0, x1 = x - w * 0.5, x + w * 0.5
    y0, y1 = y - h * 0.5, y + h * 0.5
    z0, z1 = z - d * 0.5, z + d * 0.5

    glBegin(GL_QUADS)
    # +z
    glNormal3f(0.0, 0.0, 1.0)
    glVertex3f(x0, y0, z1); glVertex3f(x1, y0, z1)
    glVertex3f(x1, y1, z1); glVertex3f(x0, y1, z1)
    # -z
    glNormal3f(0.0, 0.0, -1.0)
    glVertex3f(x1, y0, z0); glVertex3f(x0, y0, z0)
    glVertex3f(x0, y1, z0); glVertex3f(x1, y1, z0)
    # +x
    glNormal3f(1.0, 0.0, 0.0)
    glVertex3f(x1, y0, z1); glVertex3f(x1, y0, z0)
    glVertex3f(x1, y1, z0); glVertex3f(x1, y1, z1)
    # -x
    glNormal3f(-1.0, 0.0, 0.0)
    glVertex3f(x0, y0, z0); glVertex3f(x0, y0, z1)
    glVertex3f(x0, y1, z1); glVertex3f(x0, y1, z0)
    # +y
    glNormal3f(0.0, 1.0, 0.0)
    glVertex3f(x0, y1, z1); glVertex3f(x1, y1, z1)
    glVertex3f(x1, y1, z0); glVertex3f(x0, y1, z0)
    # -y
    glNormal3f(0.0, -1.0, 0.0)
    glVertex3f(x0, y0, z0); glVertex3f(x1, y0, z0)
    glVertex3f(x1, y0, z1); glVertex3f(x0, y0, z1)
    glEnd()


def draw_cylinder(radius, height, slices=20, cap_top=True, cap_bottom=True):
    """Cylinder around the y axis, centred on the origin."""
    half = height * 0.5
    step = 2.0 * math.pi / slices

    glBegin(GL_QUAD_STRIP)
    for i in range(slices + 1):
        a = i * step
        nx, nz = math.cos(a), math.sin(a)
        glNormal3f(nx, 0.0, nz)
        glVertex3f(nx * radius, -half, nz * radius)
        glVertex3f(nx * radius, half, nz * radius)
    glEnd()

    if cap_top:
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(0.0, half, 0.0)
        for i in range(slices + 1):
            a = i * step
            glVertex3f(math.cos(a) * radius, half, math.sin(a) * radius)
        glEnd()

    if cap_bottom:
        glBegin(GL_TRIANGLE_FAN)
        glNormal3f(0.0, -1.0, 0.0)
        glVertex3f(0.0, -half, 0.0)
        for i in range(slices + 1):
            a = -i * step
            glVertex3f(math.cos(a) * radius, -half, math.sin(a) * radius)
        glEnd()


def draw_disk(radius, slices=24, y=0.0):
    """Flat circle lying on the ground plane, used for the soft shadows."""
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0.0, 1.0, 0.0)
    glVertex3f(0.0, y, 0.0)
    for i in range(slices + 1):
        a = 2.0 * math.pi * i / slices
        glVertex3f(math.cos(a) * radius, y, math.sin(a) * radius)
    glEnd()


def draw_ground_quad(x0, z0, x1, z1, y=0.0, color=None):
    """Rectangle on the ground plane between two corners."""
    if color is not None:
        set_material(color, specular=(0.05, 0.05, 0.05), shininess=8.0)
    glBegin(GL_QUADS)
    glNormal3f(0.0, 1.0, 0.0)
    glVertex3f(x0, y, z0); glVertex3f(x1, y, z0)
    glVertex3f(x1, y, z1); glVertex3f(x0, y, z1)
    glEnd()


def draw_wall_quad(x0, y0, x1, y1, z, facing=1):
    """Vertical rectangle in a plane of constant z (facing +z or -z)."""
    glBegin(GL_QUADS)
    glNormal3f(0.0, 0.0, float(facing))
    glVertex3f(x0, y0, z); glVertex3f(x1, y0, z)
    glVertex3f(x1, y1, z); glVertex3f(x0, y1, z)
    glEnd()


def draw_side_quad(z0, y0, z1, y1, x, facing=1):
    """Vertical rectangle in a plane of constant x (facing +x or -x)."""
    glBegin(GL_QUADS)
    glNormal3f(float(facing), 0.0, 0.0)
    glVertex3f(x, y0, z0); glVertex3f(x, y0, z1)
    glVertex3f(x, y1, z1); glVertex3f(x, y1, z0)
    glEnd()


def draw_flat_rect(x0, z0, x1, z1, y, color, alpha=1.0):
    """Unlit coloured rectangle, used for markings that must stay bright."""
    glDisable(GL_LIGHTING)
    if alpha < 1.0:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
    glColor4f(color[0], color[1], color[2], alpha)
    glBegin(GL_QUADS)
    glVertex3f(x0, y, z0); glVertex3f(x1, y, z0)
    glVertex3f(x1, y, z1); glVertex3f(x0, y, z1)
    glEnd()
    if alpha < 1.0:
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)
