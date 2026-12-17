"""Everything that changes while the game runs.

Other modules do `import state as st` and read / write `st.something`. Always go through
`st.` (never `from state import something`): a copied value would not see later changes.
"""
import storage
from settings import ALL_CAMS, DIFFS

# --- screens and flow ---
intro = True            # the title screen with PLAY comes before the difficulty picker
menu = True             # the difficulty picker
paused = False
show_help = False
game_over = False
victory = False
fail_reason = ''        # "laser", "camera", "caught" or "time"
result = None           # filled by compute_result() when a run ends

# --- timers (seconds) ---
time_total = 300.0
time_left = 300.0
bust_t = 0.0            # > 0 while the guards are rushing in to catch the player
cam_seen_t = 0.0        # how long a camera has been looking at the player
end_t = 0.0             # seconds since the game ended (win or lose)
flash = 0.0
jam_t = 0.0             # jammer time left
boots_t = 0.0           # speed boots time left
laser_cd = 0.0
alarm_t = 0.0
step_t = 0.0

# --- run facts ---
spotted = False         # did any guard ever notice the player (ghost bonus)

# --- difficulty ---
diff_name = "Normal"
DIFF = DIFFS[diff_name]
HEAR_R = 230
security_cams = list(ALL_CAMS)   # the cameras switched on for the current difficulty

# --- things in the world ---
player = None           # created in entities.py
active_guards = []      # only the guards on duty for the current difficulty
gad = {"jam": 2, "boots": 2, "dist": 3}
lures = []
particles = []
confetti = []           # falling confetti pieces for the win celebration: [x, y, vx, vy, color]
toasts = []

# --- saved between runs ---
SND_ON = storage.load_sound_setting()
best = storage.load_best()
