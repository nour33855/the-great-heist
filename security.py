"""Who can see the player: the security cameras and the laser vault around the Phantom Emerald."""
import math
import pygame
import state as st
from settings import CAM_HALF, CAM_RANGE, LASER_R
from utils import angle_diff, clamp, dist, has_line_of_sight
from world import RARE_POS, walls


def cam_angle(cx, cy, ang, t=None):
    if t is None:
        t = pygame.time.get_ticks()
    return ang + math.sin(t/1500 + cx) * 0.55 + math.pi/6*(1 if cy > 300 else 0.3)


def camera_sees_you(cx, cy, ang):
    """True if the camera at (cx, cy) is looking at the player right now."""
    a = cam_angle(cx, cy, ang)
    d = dist((cx, cy), st.player.pos)
    if d > CAM_RANGE:
        return False
    pa = math.atan2(st.player.pos.y - cy, st.player.pos.x - cx)
    if abs(angle_diff(pa, a)) > CAM_HALF:
        return False
    return has_line_of_sight(pygame.Vector2(cx, cy), st.player.pos, walls)


def camera_sees_player():
    """The first camera that sees the player (its position), or None. Jammed cameras see nothing."""
    if st.jam_t > 0:
        return None
    for cx, cy, ang in st.security_cams:
        if camera_sees_you(cx, cy, ang):
            return (cx, cy)
    return None


def cameras_seeing_player():
    """The set of positions of every camera that sees the player (used to light up their cones)."""
    if st.jam_t > 0:
        return set()
    return {(cx, cy) for cx, cy, ang in st.security_cams if camera_sees_you(cx, cy, ang)}


# ----- lasers around the rare emerald -----


def laser_sides():
    t = pygame.time.get_ticks() / 1000.0
    c = RARE_POS; r = LASER_R
    sides = [((c.x - r, c.y - r), (c.x + r, c.y - r)), ((c.x + r, c.y - r), (c.x + r, c.y + r)),
             ((c.x + r, c.y + r), (c.x - r, c.y + r)), ((c.x - r, c.y + r), (c.x - r, c.y - r))]
    out = []
    for i, (a, b) in enumerate(sides):
        on = ((t + i * 1.0) % 4.0) < 2.2
        out.append((a, b, on))
    return out


def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby or 1
    t = clamp(((p.x - ax) * abx + (p.y - ay) * aby) / L2, 0, 1)
    return math.hypot(p.x - (ax + abx * t), p.y - (ay + aby * t))


def laser_tripped():
    if st.jam_t > 0:
        return False
    for a, b, on in laser_sides():
        if on and _seg_dist(st.player.pos, a, b) < st.player.radius + 3:
            return True
    return False
