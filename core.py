"""Window, clock and fonts. Importing this module starts pygame and opens the window."""
import os
import pygame
import random
from settings import H, TITLE, W

pygame.init()

# --- window: fit the desktop and keep mouse coords in 1280x720 space ----------
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
try:
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
except Exception:
    screen = pygame.display.set_mode((W, H))
pygame.display.set_caption(TITLE)
clock = pygame.time.Clock()

random.seed(12)

# --- fonts: SysFont is slow, so every (name, size, bold) is created once and reused ---
_fonts = {}

def get_font(name, size, bold=False):
    key = (name, size, bold)
    f = _fonts.get(key)
    if f is None:
        f = _fonts[key] = pygame.font.SysFont(name, size, bold=bold)
    return f

FONT = get_font("arial", 20)
SMALL = get_font("arial", 15)
MED = get_font("arial", 26, bold=True)
BIG = get_font("arial", 42, bold=True)
HUGE = get_font("arial", 80, bold=True)
