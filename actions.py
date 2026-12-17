"""What the player can do and what happens because of it: steal, gadgets, getting busted, winning, score."""
import math
import pygame
import random
import state as st
from settings import COLLECT_R, CYAN, EXIT_R, GOLD_2, GREEN, H, RED, W, WHITE
from storage import save_best
from utils import burst, dist, toast
from sound import sfx, stop_music
from world import EXIT_POS, artifacts, walls


def at_exit():
    return dist(st.player.pos, EXIT_POS) < EXIT_R


def all_stolen():
    """True once the eight required artifacts are in the bag (the emerald is a bonus)."""
    return st.player.carry >= 8


def nearest_artifact():
    best_a, bd = None, 99999
    for a in artifacts:
        if not a["taken"]:
            d = dist(st.player.pos, a["pos"])
            if d < bd: best_a, bd = a, d
    return best_a, bd


def collect_nearby():
    for a in artifacts:
        if a["taken"] or dist(st.player.pos, a["pos"]) >= COLLECT_R:
            continue
        take_artifact(a)
        return True
    return False


# ----- taking artifacts (replaces old collect) -----
def take_artifact(a):

    a["taken"] = True
    if a.get("rare"): st.player.bonus += 1
    else: st.player.carry += 1
    st.player.score += a["value"]
    st.flash = .25
    burst(a["pos"], GOLD_2 if not a.get("rare") else (120, 255, 190), 28, 170)
    sfx("collect")
    toast(f"Stole {a['name']}  +{a['value']:,}", GREEN)
    if st.player.carry >= 8:
        # every required piece is yours: now get out through the exit door
        toast("All 8 stolen!  Get to the EXIT!", GOLD_2)
        sfx("confirm")


def start_win():
    # all 8 stolen and the player is standing at the EXIT: win, with confetti

    st.victory = True
    for _ in range(220):
        st.confetti.append([random.uniform(0, W), random.uniform(-100, H), random.uniform(-60, 60),
                         random.uniform(80, 260), random.choice([GOLD_2, GREEN, RED, CYAN, WHITE])])


def start_bust(reason):
    # laser, camera or guard got you: alarm goes off and every guard rushes to you

    if st.bust_t > 0 or st.game_over or st.victory:
        return
    st.bust_t = 0.9
    st.fail_reason = reason
    sfx("alarm")
    for g in st.active_guards:
        g.alert = 1.0
        g.state = "chase"


# ----- throwable distraction -----
def throw_distraction():
    if st.gad["dist"] <= 0:
        toast("No distractions left", RED); return
    d = pygame.Vector2(math.cos(st.player.angle), math.sin(st.player.angle))
    land = st.player.pos.copy()
    for s in range(0, 300, 10):
        test = st.player.pos + d * s
        if any(w.collidepoint(test.x, test.y) for w in walls):
            break
        land = test
    st.gad["dist"] -= 1
    st.lures.append({"pos": land, "t": 6.0})
    sfx("clink")
    n = 0
    for g in st.active_guards:
        if g.state != "chase" and dist(g.pos, land) < 760:
            g.lure(land); n += 1
    toast(f"Distraction thrown - {n} guard(s) went to check", GOLD_2)


# ----- gadgets -----
def use_jammer():

    if st.jam_t > 0: return
    if st.gad["jam"] <= 0: toast("No jammers left", RED); return
    st.gad["jam"] -= 1; st.jam_t = 8.0; sfx("jam"); toast("Cameras and lasers jammed for 8 seconds", (120, 200, 255))


def use_boots():

    if st.boots_t > 0: return
    if st.gad["boots"] <= 0: toast("No speed boosts left", RED); return
    st.gad["boots"] -= 1; st.boots_t = 6.0; sfx("boots"); toast("Speed boots on for 6 seconds", (120, 255, 160))


# ----- result / score -----


BUST_TEXT = {"laser": "You touched a laser!", "camera": "A camera spotted you!",
             "caught": "The guards caught you!", "time": ""}


def compute_result():

    win = st.victory
    loot = st.player.score
    tb = int(max(0, st.time_left)) * 5 if win else 0
    sb = 1000 if (win and not st.spotted) else 0
    sub = (loot + tb + sb) if win else int(loot * .25)
    final = int(sub * st.DIFF["mult"])
    elapsed = int(st.time_total - st.time_left)
    rank = "C"
    if win:
        rank = "S" if final >= 12000 else "A" if final >= 8500 else "B" if final >= 5500 else "C"
    else:
        rank = "F"
    rec = st.best.setdefault(st.diff_name, {})
    new_score = new_time = False
    if win:
        if final > rec.get("score", 0): rec["score"] = final; new_score = True
        if elapsed < rec.get("time", 10 ** 6): rec["time"] = elapsed; new_time = True
        save_best(st.best)
    st.result = dict(win=win, loot=loot, tb=tb, sb=sb, final=final, elapsed=elapsed, rank=rank,
                  new_score=new_score, new_time=new_time, bonus=st.player.bonus)
    stop_music()   # the music steps aside so the win / lose sting is heard cleanly
    sfx("win" if win else "lose")


def fmt_time(s):
    return f"{s // 60:02d}:{s % 60:02d}"
