"""Fixed numbers: window size, colours, difficulty table, artifact list, camera layout.
Nothing in here changes while the game runs (that lives in state.py)."""
import math


W, H = 1280, 720


FPS = 60


WORLD_W, WORLD_H = 3200, 2200


TITLE = "THE GREAT HEIST - Museum Robbery"


# ---------- colors ----------
BG = (10, 12, 16)
FLOOR = (50, 48, 43)
FLOOR_2 = (57, 54, 47)
WALL = (26, 24, 23)
WALL_EDGE = (110, 88, 55)
GOLD = (224, 174, 65)
GOLD_2 = (255, 216, 105)
WHITE = (238, 238, 232)
MUTED = (158, 160, 166)
RED = (225, 65, 64)
RED_DARK = (112, 30, 31)
BLUE = (54, 139, 255)
GREEN = (55, 190, 103)
GREEN_DARK = (25, 95, 56)
ORANGE = (242, 137, 47)
CYAN = (63, 205, 218)
PURPLE = (165, 94, 230)


# ---------- floor, wall and carpet colours ----------
STONE = (92, 76, 58)
STONE_2 = (84, 69, 53)
GROUT = (58, 47, 36)
WALL_TOP = (112, 92, 68)
WALL_FRONT = (62, 50, 38)
WALL_H = 20
CARPET = (118, 34, 32)
CARPET_EDGE = (176, 128, 62)


# ---------- security cameras (visual cones that also spot the player) ----------
# static security cameras (decor with red cones; purely visual)
ALL_CAMS = [
    (38, 330, 0.0), (3162, 330, math.pi), (38, 1000, 0.0),
    (3162, 1000, math.pi), (1600, 38, math.pi/2), (38, 1700, 0.0),
    (3162, 1700, math.pi), (800, 38, math.pi/2), (2400, 38, math.pi/2),
]
CAM_RANGE = 320
CAM_HALF = 0.30


# ---------- v2: humans, police, valuables, exploration fog ----------
ART_TYPES = [
    ("Royal Crown", 900), ("Blue Diamond", 1000), ("Golden Mask", 800), ("Ancient Vase", 400),
    ("Gold Statue", 700), ("Ruby Necklace", 600), ("Emerald Scepter", 750), ("Rare Painting", 500),
]


# ----- difficulty -----
DIFFS = {
    "Easy":   dict(time=390, spd=.65, vis=.7, detect=.5, cams=4, hear=130, jam=4, boots=3, dist=5, mult=1.0,
                   guards=3, react=.7,
                   desc="3 guards, slow to react, lots of gadgets"),
    "Normal": dict(time=330, spd=.8, vis=.82, detect=.7, cams=7, hear=170, jam=3, boots=3, dist=4, mult=1.5,
                   guards=4, react=1.0,
                   desc="4 guards, normal reactions"),
    "Hard":   dict(time=270, spd=.95, vis=.95, detect=.9, cams=9, hear=220, jam=2, boots=2, dist=3, mult=2.0,
                   guards=5, react=1.35,
                   desc="5 guards, fast reactions, sharper eyes"),
}


DIFF_NAMES = list(DIFFS)


DUTY_ORDER = ["G2", "G4", "G1", "G3", "G5"]   # who gets posted first, so the map stays spread out


# ---------- misc tuning ----------
SR = 32000   # sample rate for every sound effect and for the music
LASER_R = 95
FOG_S = 16
VIS_R = 330
COLLECT_R = 65      # how close the player must be to steal an artifact (the E prompt uses the same number)
EXIT_R = 80         # how close to the exit door counts as "at the exit"
