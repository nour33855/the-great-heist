"""The camera that follows the player around the big museum."""
import state as st
from settings import H, W, WORLD_H, WORLD_W
from utils import clamp, lerp


# ---------- camera ----------
class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0

    def update(self):
        # Smooth follow, like a modern top-down game.
        target_x = st.player.pos.x - W/2
        target_y = st.player.pos.y - H/2
        self.x = lerp(self.x, target_x, .12)
        self.y = lerp(self.y, target_y, .12)
        self.x = clamp(self.x, 0, WORLD_W-W)
        self.y = clamp(self.y, 0, WORLD_H-H)


camera = Camera()
