"""Path finding for the guards: a coarse grid laid over the museum, searched with A*.

Guards used to walk in a straight line and got stuck on the first wall between them and their target.
Now, when the straight line is blocked, they follow a path around the walls and display cases.
"""
import heapq

import pygame

from settings import WORLD_H, WORLD_W
from world import solids

CELL = 20                         # grid cell size in pixels
NAV_R = 18                        # a cell is blocked if its centre is closer than this to a solid
BODY = 16                         # guard body radius (the same one entities.Guard uses for collisions)
COLS, ROWS = WORLD_W // CELL, WORLD_H // CELL
_SQ2 = 1.41421356
_NEIGHBOURS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
               (1, 1, _SQ2), (1, -1, _SQ2), (-1, 1, _SQ2), (-1, -1, _SQ2))

_blocked = bytearray(COLS * ROWS)


def _build():
    for r in solids:
        g = r.inflate(2 * NAV_R, 2 * NAV_R)
        for cy in range(max(0, g.top // CELL), min(ROWS, g.bottom // CELL + 1)):
            for cx in range(max(0, g.left // CELL), min(COLS, g.right // CELL + 1)):
                if g.collidepoint(cx * CELL + CELL // 2, cy * CELL + CELL // 2):
                    _blocked[cy * COLS + cx] = 1


    # the border of the grid is always blocked (the museum's outer walls are there anyway)
    for cx in range(COLS):
        _blocked[cx] = _blocked[(ROWS - 1) * COLS + cx] = 1
    for cy in range(ROWS):
        _blocked[cy * COLS] = _blocked[cy * COLS + COLS - 1] = 1


_build()


def _free(cx, cy):
    return 0 <= cx < COLS and 0 <= cy < ROWS and not _blocked[cy * COLS + cx]


def _cell(p):
    return int(p[0] // CELL), int(p[1] // CELL)


def _nearest_free(c, max_ring=8):
    """The free cell closest to c (c itself if it is free), or None."""
    if _free(*c):
        return c
    for ring in range(1, max_ring + 1):
        best, best_d = None, 1e9
        for dy in range(-ring, ring + 1):
            for dx in range(-ring, ring + 1):
                if max(abs(dx), abs(dy)) != ring:
                    continue
                n = (c[0] + dx, c[1] + dy)
                if _free(*n) and dx * dx + dy * dy < best_d:
                    best, best_d = n, dx * dx + dy * dy
        if best:
            return best
    return None


def line_clear(a, b):
    """True if a guard-sized body can walk the straight line a -> b without touching a solid."""
    box = pygame.Rect(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]) + 1, abs(a[1] - b[1]) + 1)
    box.inflate_ip(2 * BODY + 2, 2 * BODY + 2)
    for i in box.collidelistall(solids):
        if solids[i].inflate(2 * BODY, 2 * BODY).clipline((a[0], a[1]), (b[0], b[1])):
            return False
    return True


def find_path(start, goal, max_nodes=20000):
    """A list of points to walk through to get from start to goal, or None if there is no way."""
    s = _nearest_free(_cell(start))
    g = _nearest_free(_cell(goal))
    if s is None or g is None:
        return None
    goal_pt = pygame.Vector2(goal)
    if s == g:
        return [goal_pt]
    # cells are plain integers (row * COLS + col) and the border of the grid is always blocked,
    # so the inner loop needs no bounds checks: this is the hot part of the game's AI
    si, gi = s[1] * COLS + s[0], g[1] * COLS + g[0]
    gx, gy = g
    blocked = _blocked
    cost = {si: 0.0}
    came = {si: -1}
    open_ = [(0.0, si)]
    offsets = ((1, 1.0), (-1, 1.0), (COLS, 1.0), (-COLS, 1.0),
               (COLS + 1, _SQ2), (COLS - 1, _SQ2), (-COLS + 1, _SQ2), (-COLS - 1, _SQ2))
    expanded = 0
    found = False
    while open_:
        _, cur = heapq.heappop(open_)
        if cur == gi:
            found = True
            break
        expanded += 1
        if expanded > max_nodes:
            break
        base = cost[cur]
        for off, w in offsets:
            n = cur + off
            if blocked[n]:
                continue
            if w > 1.0:                           # diagonal: no cutting corners
                dx = 1 if off in (COLS + 1, -COLS + 1) else -1
                dy = COLS if off > 0 else -COLS
                if blocked[cur + dx] or blocked[cur + dy]:
                    continue
            nc = base + w
            if nc < cost.get(n, 1e18):
                cost[n] = nc
                came[n] = cur
                ddy, ddx = divmod(n, COLS)
                ddx, ddy = abs(ddx - gx), abs(ddy - gy)
                heapq.heappush(open_, (nc + ddx + ddy + (_SQ2 - 2) * min(ddx, ddy), n))
    if not found:
        return None
    cells = []
    c = gi
    while c != -1:
        cells.append(c)
        c = came[c]
    cells.reverse()
    pts = []
    for c in cells[1:]:
        cy, cx = divmod(c, COLS)
        pts.append(pygame.Vector2(cx * CELL + CELL / 2, cy * CELL + CELL / 2))
    # string pulling: skip every waypoint we can reach in a straight line
    out = []
    anchor = pygame.Vector2(start)
    i = 0
    while i < len(pts):
        j = min(len(pts) - 1, i + 14)
        while j > i and not line_clear(anchor, pts[j]):
            j -= 1
        out.append(pts[j])
        anchor = pts[j]
        i = j + 1
    if line_clear(anchor, goal_pt):
        out.append(goal_pt)
    return out
