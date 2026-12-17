"""Small helpers: maths, line of sight, text drawing, particles and the on-screen toasts."""
import math
import pygame
import random
from dataclasses import dataclass
import state as st
from settings import GOLD, GOLD_2, H, W, WHITE
from core import FONT, SMALL


# ---------- helpers ----------


# ---------- helpers ----------
def clamp(v, a, b):
    return max(a, min(b, v))


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def angle_diff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def lerp(a, b, t):
    return a + (b - a) * t


def world_to_screen(p, camera):
    return pygame.Vector2(p[0] - camera.x, p[1] - camera.y)


def ray_hits_rect(start, end, rect):
    # pygame's clipline is ideal for line-of-sight checks.
    return rect.clipline((start[0], start[1]), (end[0], end[1]))


def has_line_of_sight(a, b, walls):
    for r in walls:
        if ray_hits_rect(a, b, r):
            return False
    return True


def make_overlay(points, pad=4):
    """A small transparent surface that just covers `points` (clipped to the screen).

    Returns (surface, (x, y)) where (x, y) is where to blit it, or None if it is off screen.
    Draw with the points minus (x, y). Much cheaper than a fresh full-screen surface per shape."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    box = pygame.Rect(int(min(xs)) - pad, int(min(ys)) - pad,
                      int(max(xs) - min(xs)) + 2 * pad + 1, int(max(ys) - min(ys)) + 2 * pad + 1)
    box = box.clip(pygame.Rect(0, 0, W, H))
    if box.w <= 0 or box.h <= 0:
        return None
    return pygame.Surface(box.size, pygame.SRCALPHA), box.topleft


def draw_text(surface, text, pos, font=FONT, color=WHITE, anchor="topleft"):
    img = font.render(text, True, color)
    rect = img.get_rect()
    setattr(rect, anchor, pos)
    surface.blit(img, rect)


# ---------- particles ----------


# ---------- particles ----------
@dataclass
class Particle:
    pos: pygame.Vector2
    vel: pygame.Vector2
    life: float
    size: float
    color: tuple

    def update(self, dt):
        self.pos += self.vel * dt
        self.life -= dt
        self.vel *= 0.94

    def draw(self, surf, cam):
        if self.life <= 0:
            return
        p = world_to_screen(self.pos, cam)
        pygame.draw.circle(surf, self.color, (int(p.x), int(p.y)),
                           max(1, int(self.size * self.life)))


def burst(pos, color, count=18, speed=120):
    for _ in range(count):
        a = random.random() * math.tau
        s = random.uniform(speed * .25, speed)
        st.particles.append(Particle(
            pygame.Vector2(pos),
            pygame.Vector2(math.cos(a), math.sin(a)) * s,
            random.uniform(.35, .9),
            random.uniform(2, 5),
            color
        ))


# ---------- small UI pieces shared by the HUD, menus and minimap ----------


def panel(surf, rect, border=GOLD, alpha=215, radius=10):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (14, 14, 18, alpha), s.get_rect(), border_radius=radius)
    pygame.draw.rect(s, (*border, 255), s.get_rect(), 2, border_radius=radius)
    surf.blit(s, rect.topleft)


def diamond(surf, c, r, color=GOLD):
    pygame.draw.polygon(surf, color, [(c[0], c[1]-r), (c[0]+r, c[1]), (c[0], c[1]+r), (c[0]-r, c[1])])


def keycap(surf, rect, label, font=SMALL):
    pygame.draw.rect(surf, (28, 28, 34), rect, border_radius=4)
    pygame.draw.rect(surf, (190, 190, 190), rect, 2, border_radius=4)
    draw_text(surf, label, rect.center, font, WHITE, "center")


# ---------- toasts: short messages near the top of the screen ----------


def toast(text, color=GOLD_2):
    st.toasts.append([text, color, 2.8])
    del st.toasts[:-3]
