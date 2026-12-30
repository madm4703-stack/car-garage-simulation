"""Text on screen (2D overlay) and text on the floor (3D textures)."""

import pygame
from OpenGL.GL import *


def make_text_texture(text, size=64, color=(255, 255, 255), background=None):
    """Render a string into an OpenGL texture; returns (texture, w, h)."""
    font = pygame.font.Font(None, size)
    surface = font.render(text, True, color, background)
    width, height = surface.get_size()
    data = pygame.image.tostring(surface, "RGBA", True)

    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)
    return texture, width, height


def draw_floor_text(texture, width, height, x, z, scale=0.012, spin=90.0):
    """Paint a texture flat on the ground, centred on (x, z)."""
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, texture)
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_FALSE)
    glColor4f(1.0, 1.0, 1.0, 1.0)

    w, h = width * scale * 0.5, height * scale * 0.5
    glPushMatrix()
    glTranslatef(x, 0.03, z)
    glRotatef(spin, 0.0, 1.0, 0.0)
    glRotatef(-90.0, 1.0, 0.0, 0.0)
    glBegin(GL_QUADS)
    glTexCoord2f(0.0, 0.0); glVertex3f(-w, -h, 0.0)
    glTexCoord2f(1.0, 0.0); glVertex3f(w, -h, 0.0)
    glTexCoord2f(1.0, 1.0); glVertex3f(w, h, 0.0)
    glTexCoord2f(0.0, 1.0); glVertex3f(-w, h, 0.0)
    glEnd()
    glPopMatrix()

    glDepthMask(GL_TRUE)
    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)


class Hud:
    """Small 2D overlay drawn on top of the 3D scene."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cache = {}
        self.big = pygame.font.Font(None, 30)
        self.small = pygame.font.Font(None, 22)

    def _texture(self, text, font, color):
        key = (text, id(font), color)
        if key not in self.cache:
            surface = font.render(text, True, color)
            data = pygame.image.tostring(surface, "RGBA", True)
            texture = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, texture)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, surface.get_width(),
                         surface.get_height(), 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
            self.cache[key] = (texture, surface.get_width(), surface.get_height())
        return self.cache[key]

    def text(self, value, x, y, color=(255, 255, 255), small=False):
        texture, w, h = self._texture(value, self.small if small else self.big, color)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, texture)
        glColor4f(1.0, 1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 0.0); glVertex2f(x, y - h)
        glTexCoord2f(1.0, 0.0); glVertex2f(x + w, y - h)
        glTexCoord2f(1.0, 1.0); glVertex2f(x + w, y)
        glTexCoord2f(0.0, 1.0); glVertex2f(x, y)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        return w, h

    def panel(self, x, y, w, h, alpha=0.42):
        """A soft dark plate behind the text, so it reads over the sky."""
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.05, 0.06, 0.09, alpha)
        glBegin(GL_QUADS)
        glVertex2f(x, y)
        glVertex2f(x + w, y)
        glVertex2f(x + w, y + h)
        glVertex2f(x, y + h)
        glEnd()
        glColor4f(1.0, 1.0, 1.0, 1.0)

    def begin(self):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.width, 0, self.height, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def end(self):
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        glEnable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopMatrix()
