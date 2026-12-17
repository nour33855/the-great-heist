"""The museum itself: walls, display cases, columns, the artifacts, the rare emerald and the exit."""
import pygame
from settings import ART_TYPES, WORLD_H, WORLD_W
from utils import dist


# ---------- world ----------
walls = []


decor = []


# Outer museum walls
walls += [
    pygame.Rect(0, 0, WORLD_W, 35),
    pygame.Rect(0, WORLD_H - 35, WORLD_W, 35),
    pygame.Rect(0, 0, 35, WORLD_H),
    pygame.Rect(WORLD_W - 35, 0, 35, WORLD_H),
]


# Main room boundaries. The gaps create doorways.
room_layout = [
    # upper-left gallery
    (80, 80, 920, 520),
    # upper-middle gallery
    (1060, 80, 1080, 520),
    # upper-right gallery
    (2180, 80, 940, 520),
    # middle-left gallery
    (80, 680, 760, 600),
    # central gallery
    (920, 680, 1360, 600),
    # middle-right gallery
    (2360, 680, 760, 600),
    # lower-left
    (80, 1360, 900, 700),
    # lower-middle
    (1040, 1360, 1060, 700),
    # lower-right
    (2180, 1360, 940, 700),
]


# Draw only walls around each room with doorway gaps.
def add_room_walls(x, y, w, h):
    thickness = 24
    # top/bottom split into doors
    segments = [
        (x, x+w*.42),
        (x+w*.58, x+w)
    ]
    for a,b in segments:
        walls.append(pygame.Rect(a, y, b-a, thickness))
        walls.append(pygame.Rect(a, y+h-thickness, b-a, thickness))
    # left/right
    segments_v = [
        (y, y+h*.38),
        (y+h*.62, y+h)
    ]
    for a,b in segments_v:
        walls.append(pygame.Rect(x, a, thickness, b-a))
        walls.append(pygame.Rect(x+w-thickness, a, thickness, b-a))


for room in room_layout:
    add_room_walls(*room)


# Add some interior walls / corridors.
interior_walls = [
    pygame.Rect(1010, 105, 32, 410),
    pygame.Rect(2140, 110, 32, 390),
    pygame.Rect(80, 650, 650, 25),
    pygame.Rect(150, 1250, 600, 25),
    pygame.Rect(2450, 650, 500, 25),
    pygame.Rect(2280, 1250, 650, 25),
    pygame.Rect(900, 740, 28, 420),
    pygame.Rect(2250, 730, 28, 430),
    pygame.Rect(1010, 1390, 28, 430),
    pygame.Rect(2150, 1390, 28, 430),
]


walls.extend(interior_walls)


# Museum display plinths / cases
def add_case(x, y, w=90, h=70):
    decor.append(("case", pygame.Rect(x, y, w, h)))


for x,y in [
    (250,170),(500,330),(760,160),(1210,160),(1510,320),(1820,170),
    (2380,180),(2680,330),(2960,180),
    (220,790),(520,1020),(730,820),(1170,790),(1510,1030),(1840,820),
    (2500,790),(2780,1030),(3000,820),
    (250,1490),(520,1740),(790,1510),(1200,1510),(1510,1770),(1840,1510),
    (2370,1510),(2680,1770),(2960,1510)
]:
    add_case(x,y)


# Decorative columns
for x in range(130, WORLD_W-100, 250):
    for y in (125, 610, 1320, 2010):
        decor.append(("column", pygame.Rect(x, y, 22, 22)))


for y in range(160, WORLD_H-100, 250):
    for x in (120, 3050):
        decor.append(("column", pygame.Rect(x, y, 22, 22)))


# everything the player and the guards cannot walk through. Cases and columns block walking but
# not sight (walls only are used for line of sight).
# The columns at y = 610 and y = 1320 stand in the 50 px walkways between the gallery rows; as solid
# objects they would close those walkways, so they stay purely decorative.
_WALKWAY_COLUMN_Y = (610, 1320)
solids = walls + [r for kind, r in decor if kind == "case" or r.y not in _WALKWAY_COLUMN_Y]


# ---------- objective objects ----------
artifact_positions = [
    (300,220), (1270,240), (2470,230),
    (690,1130), (1810,1110), (2870,1110),
    (720,1860), (2460,1660)
]   # exactly 8 artifacts: the HUD, the exit check and the results screen all use 8


EXIT_POS = pygame.Vector2(WORLD_W/2, WORLD_H-120)


# each artifact: where it is, what it is (ART_TYPES), and a copy of its value for restarts
artifacts = []
for _i, _p in enumerate(artifact_positions):
    _kind = _i % len(ART_TYPES)
    _name, _value = ART_TYPES[_kind]
    artifacts.append({"pos": pygame.Vector2(_p), "name": _name, "taken": False,
                        "value": _value, "base": _value, "kind": _kind})


# ----- artifacts: the rare laser-guarded piece -----


def _free_rect(r, pad=0):
    rr = r.inflate(pad * 2, pad * 2)
    if any(rr.colliderect(w) for w in walls):
        return False
    for kind, d in decor:
        if kind == "case" and rr.colliderect(d.inflate(30, 30)):
            return False
    return True


RARE_POS = None


for _c in [(1620, 880), (1600, 980), (1700, 1000), (1560, 860), (1650, 800)]:
    if _free_rect(pygame.Rect(_c[0] - 110, _c[1] - 110, 220, 220)) and all(dist(_c, a["pos"]) > 220 for a in artifacts):
        RARE_POS = pygame.Vector2(_c); break


if RARE_POS is None:
    RARE_POS = pygame.Vector2(1620, 880)


artifacts.append({"pos": RARE_POS.copy(), "name": "The Phantom Emerald", "taken": False, "value": 3000,
                "base": 3000, "kind": 0, "rare": True})
