"""Everything drawn on top of the game: HUD, timer, toasts, gadget bar, help and result screens."""
import math
import pygame
import state as st
from settings import BLUE, COLLECT_R, GOLD, GOLD_2, GREEN, H, MUTED, RED, W, WHITE
from core import BIG, FONT, MED, SMALL, get_font
from utils import clamp, diamond, draw_text, keycap, panel, world_to_screen
from viewport import camera
from actions import all_stolen, fmt_time, nearest_artifact


_timer_font = None


def draw_ornate_timer(surf, tp, txt):
    global _timer_font
    if _timer_font is None:
        _timer_font = get_font("georgia", 38, bold=True)
    # bronze frame, layered
    pygame.draw.rect(surf, (52, 32, 16), tp.inflate(8, 8), border_radius=14)
    pygame.draw.rect(surf, (120, 78, 36), tp.inflate(4, 4), border_radius=12)
    pygame.draw.rect(surf, (226, 176, 82), tp, border_radius=11)
    inner = tp.inflate(-8, -8)
    pygame.draw.rect(surf, (28, 18, 12), inner, border_radius=8)
    pygame.draw.rect(surf, (150, 100, 46), inner, 1, border_radius=8)
    # corner studs
    for cx, cy in (tp.topleft, tp.topright, tp.bottomleft, tp.bottomright):
        pygame.draw.circle(surf, (250, 214, 120), (cx, cy), 5)
        pygame.draw.circle(surf, (110, 70, 28), (cx, cy), 5, 1)
    # analog clock
    cc = (tp.x+38, tp.centery)
    pygame.draw.circle(surf, (70, 44, 20), cc, 24)
    pygame.draw.circle(surf, (214, 164, 74), cc, 22)
    pygame.draw.circle(surf, (244, 234, 208), cc, 18)
    pygame.draw.circle(surf, (120, 80, 36), cc, 18, 1)
    for k in range(12):
        a = k*math.pi/6
        r1 = 14 if k % 3 == 0 else 15
        pygame.draw.line(surf, (60, 40, 22), (cc[0]+math.sin(a)*r1, cc[1]-math.cos(a)*r1), (cc[0]+math.sin(a)*17, cc[1]-math.cos(a)*17), 2 if k % 3 == 0 else 1)
    mins_left = max(0, st.time_left)/60.0
    ma = (mins_left % 1.0)*2*math.pi
    ha = (mins_left/12.0)*2*math.pi
    pygame.draw.line(surf, (30, 20, 12), cc, (cc[0]+math.sin(ha)*9, cc[1]-math.cos(ha)*9), 3)
    pygame.draw.line(surf, (30, 20, 12), cc, (cc[0]+math.sin(ma)*14, cc[1]-math.cos(ma)*14), 2)
    pygame.draw.circle(surf, (30, 20, 12), cc, 2)
    col = (255, 255, 255) if st.time_left > 30 else (255, 120, 110)
    draw_text(surf, txt, (tp.x+72, tp.centery+1), _timer_font, col, "midleft")


def draw_ui(surf):
    # logo (top-left)
    lg = pygame.Rect(14, 12, 260, 66)
    panel(surf, lg, border=(120, 96, 52), alpha=200, radius=6)
    pygame.draw.circle(surf, (40, 36, 34), (46, 52), 20)
    pygame.draw.ellipse(surf, (20, 20, 24), (24, 26, 44, 12))
    pygame.draw.rect(surf, (20, 20, 24), (34, 14, 24, 18), border_radius=5)
    draw_text(surf, "THE GREAT", (98, 20), get_font("georgia", 20, bold=True), GOLD_2)
    draw_text(surf, "HEIST", (98, 38), get_font("georgia", 30, bold=True), GOLD_2)

    # objectives
    ob = pygame.Rect(14, 88, 250, 112)
    panel(surf, ob, border=(120, 96, 52), alpha=200, radius=6)
    draw_text(surf, "Objectives:", (28, 96), MED, WHITE)
    diamond(surf, (34, 134), 6)
    draw_text(surf, f"Collect 8 Artifacts  ({st.player.carry}/8)", (48, 124), SMALL, WHITE)
    if all_stolen():
        draw_text(surf, "Escape through the EXIT", (48, 145), SMALL, (120, 255, 140))
    diamond(surf, (34, 178), 6, (190, 90, 255))
    draw_text(surf, f"Bonus: Phantom Emerald ({st.player.bonus}/1)", (48, 170), SMALL, (210, 160, 255))

    # timer pill
    elapsed = max(0, int(st.time_left))
    mins, secs = divmod(elapsed, 60)
    tp = pygame.Rect(W//2-110, 8, 220, 56)
    draw_ornate_timer(surf, tp, f"{mins:02d}:{secs:02d}")

    # score pill
    sp = pygame.Rect(W-186, 10, 170, 38)
    panel(surf, sp, border=(120, 96, 52), alpha=225, radius=8)
    pygame.draw.polygon(surf, GOLD,
[(sp.x+22+math.cos(math.radians(-90+36*i))*(11 if i%2==0 else 5),
            sp.centery+math.sin(math.radians(-90+36*i))*(11 if i%2==0 else 5)) for i in range(10)])
    draw_text(surf, f"Score:  {st.player.score:,}", (sp.x+42, sp.centery), FONT, WHITE, "midleft")

    # avatar + health bar (bottom-left)
    av = (58, H-56)
    pygame.draw.circle(surf, (14, 16, 24), av, 38)
    pygame.draw.circle(surf, (60, 120, 220), av, 40, 4)
    pygame.draw.circle(surf, (36, 40, 52), (av[0], av[1]-2), 26)
    pygame.draw.ellipse(surf, (10, 10, 14), (av[0]-17, av[1]-14, 34, 30))
    pygame.draw.rect(surf, (210, 180, 150), (av[0]-12, av[1]-4, 24, 7))
    bar = pygame.Rect(100, H-48, 200, 14)
    pygame.draw.rect(surf, (14, 18, 40), bar, border_radius=7)
    pygame.draw.rect(surf, BLUE, (bar.x, bar.y, bar.w*clamp(st.player.health/100, 0, 1), bar.h), border_radius=7)
    pygame.draw.rect(surf, (60, 110, 220), bar, 2, border_radius=7)
    max_alert = max([g.alert for g in st.active_guards] + [0])
    if max_alert > .02:
        ab = pygame.Rect(100, H-68, 200, 8)
        pygame.draw.rect(surf, (20, 16, 18), ab, border_radius=4)
        pygame.draw.rect(surf, RED, (ab.x, ab.y, ab.w*max_alert, ab.h), border_radius=4)
        draw_text(surf, "ALERT", (ab.right+8, ab.centery), SMALL, RED, "midleft")

    # prompt near the player
    a, d = nearest_artifact()
    pp = world_to_screen(st.player.pos, camera)
    label = None
    if a and d < COLLECT_R:
        label = "Collect"
    if label:
        w = 112 if label == "Collect" else 106
        box = pygame.Rect(pp.x-w//2+6, pp.y+34, w, 32)
        panel(surf, box, border=(90, 90, 96), alpha=235, radius=7)
        keycap(surf, pygame.Rect(box.x+8, box.y+5, 22, 22), "E")
        draw_text(surf, label, (box.x+38, box.centery), FONT, WHITE, "midleft")

    # controls panel
    cp = pygame.Rect(W-214, H-116, 200, 104)
    panel(surf, cp, border=(90, 90, 96), alpha=215, radius=6)
    for i, k in enumerate("WASD"):
        keycap(surf, pygame.Rect(cp.x+10+i*24, cp.y+10, 22, 22), k)
    draw_text(surf, "Move", (cp.x+118, cp.y+21), FONT, WHITE, "midleft")
    keycap(surf, pygame.Rect(cp.x+10, cp.y+40, 22, 22), "E")
    draw_text(surf, "Interact", (cp.x+118, cp.y+51), FONT, WHITE, "midleft")
    keycap(surf, pygame.Rect(cp.x+10, cp.y+70, 52, 22), "SHIFT")
    draw_text(surf, "Sneak", (cp.x+118, cp.y+81), FONT, WHITE, "midleft")


def draw_overlay_message(surf, title, subtitle, color=GOLD_2):
    ov = pygame.Surface((W,H), pygame.SRCALPHA)
    ov.fill((0,0,0,165))
    surf.blit(ov,(0,0))
    draw_text(surf,title,(W/2,H/2-40),BIG,color,"center")
    draw_text(surf,subtitle,(W/2,H/2+15),MED,WHITE,"center")


def draw_toasts(surf, dt):
    y = 84
    for t in st.toasts:
        a = clamp(int(255 * min(1, t[2] / .6)), 0, 255)
        f = get_font("arial", 22, bold=True)
        img = f.render(t[0], True, t[1])
        box = img.get_rect(center=(W // 2, y)).inflate(26, 12)
        s = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (14, 14, 18, int(200 * a / 255)), s.get_rect(), border_radius=8)
        surf.blit(s, box.topleft)
        img.set_alpha(a)
        surf.blit(img, img.get_rect(center=box.center))
        t[2] -= dt
        y += 40
    st.toasts[:] = [t for t in st.toasts if t[2] > 0]


def draw_gadgets(surf):
    items = [("Q", "Jammer", st.gad["jam"], st.jam_t, (120, 200, 255)), ("F", "Boots", st.gad["boots"], st.boots_t, (120, 255, 160)),
                ("G", "Distract", st.gad["dist"], 0, GOLD_2)]
    x0 = W // 2 - 195; y = H - 66
    for i, (k, name, n, t, col) in enumerate(items):
        r = pygame.Rect(x0 + i * 135, y, 125, 52)
        panel(surf, r, border=col if t > 0 else (90, 90, 96), alpha=220, radius=7)
        keycap(surf, pygame.Rect(r.x + 8, r.y + 8, 22, 22), k)
        draw_text(surf, name, (r.x + 38, r.y + 18), SMALL, WHITE, "midleft")
        label = f"{t:.0f}s active" if t > 0 else f"x{n}"
        draw_text(surf, label, (r.x + 38, r.y + 37), SMALL, col if t > 0 else MUTED, "midleft")
    # stealth status
    if st.player.sneaking: status, sc = "SNEAKING", (120, 200, 255)
    elif st.player.moving: status, sc = "RUNNING - guards can hear you", (255, 200, 90)
    else: status, sc = "STILL", MUTED
    draw_text(surf, status, (100, H - 28), SMALL, sc, "midleft")
    if st.alarm_t > 0 and int(st.alarm_t * 4) % 2 == 0:
        draw_text(surf, "ALARM!", (W // 2, 120), BIG, RED, "center")


def draw_red_alarm(surf, strength):
    # pulsing red screen and dark red edges (strength 0..1)
    pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 90.0)
    red = pygame.Surface((W, H), pygame.SRCALPHA)
    red.fill((255, 0, 0, int(strength * (40 + 60 * pulse))))
    surf.blit(red, (0, 0))
    edge = pygame.Surface((W, H), pygame.SRCALPHA)
    for i in range(8):
        pygame.draw.rect(edge, (200, 0, 0, 25), (i * 8, i * 8, W - i * 16, H - i * 16), 8)
    surf.blit(edge, (0, 0))


def draw_result(surf):
    ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((0, 0, 0, 190)); surf.blit(ov, (0, 0))
    r = pygame.Rect(W // 2 - 340, 110, 680, 480)
    panel(surf, r, border=GREEN if st.result["win"] else RED, alpha=245, radius=14)
    title = "YOU ARE THE WINNER!" if st.result["win"] else ("TIME'S UP!" if st.fail_reason == "time" else "BUSTED!")
    draw_text(surf, title, (r.centerx, r.y + 42), BIG, GREEN if st.result["win"] else RED, "center")
    sub = "You stole all 8 artifacts and vanished!" if st.result["win"] else ("The alarm went off and you were caught." if st.fail_reason != "time" else "You ran out of time.")
    draw_text(surf, sub, (r.centerx, r.y + 82), SMALL, MUTED, "center")
    rows = [("Artifacts stolen", f"{st.player.carry} / 8" + (f"  + {st.result['bonus']} rare" if st.result["bonus"] else "")),
            ("Loot value", f"{st.result['loot']:,}"),
            ("Time bonus", f"+{st.result['tb']:,}"), ("Ghost bonus (never spotted)", f"+{st.result['sb']:,}"),
            (f"Difficulty: {st.diff_name}", f"x{st.DIFF['mult']}"), ("Time taken", fmt_time(st.result["elapsed"]))]
    for i, (a, b) in enumerate(rows):
        y = r.y + 130 + i * 38
        draw_text(surf, a, (r.x + 50, y), FONT, WHITE, "midleft")
        draw_text(surf, b, (r.x + 400, y), FONT, GOLD_2, "midright")
    draw_text(surf, "FINAL SCORE", (r.x + 50, r.y + 372), FONT, MUTED, "midleft")
    draw_text(surf, f"{st.result['final']:,}", (r.x + 50, r.y + 408), BIG, GOLD_2, "midleft")
    draw_text(surf, st.result["rank"], (r.right - 110, r.y + 270), get_font("georgia", 120, bold=True),
                GOLD_2 if st.result["win"] else RED, "center")
    rec = st.best.get(st.diff_name, {})
    bs = rec.get("score"); bt = rec.get("time")
    draw_text(surf, f"Best score: {bs:,}" if bs else "Best score: -", (r.right - 50, r.y + 372), SMALL, WHITE, "midright")
    draw_text(surf, f"Best time: {fmt_time(bt)}" if bt else "Best time: -", (r.right - 50, r.y + 396), SMALL, WHITE, "midright")
    if st.result["new_score"] or st.result["new_time"]:
        draw_text(surf, "NEW RECORD!", (r.right - 50, r.y + 420), FONT, GREEN, "midright")
    draw_text(surf, "R = play again     ENTER = main menu", (r.centerx, r.bottom - 22), SMALL, WHITE, "center")


def draw_help(surf):
    box = pygame.Rect(240, 110, 800, 500)
    pygame.draw.rect(surf, (8, 10, 14), box, border_radius=12)
    pygame.draw.rect(surf, GOLD, box, 2, border_radius=12)
    draw_text(surf, "HOW TO PLAY", (box.centerx, box.y + 35), BIG, GOLD_2, "center")
    lines = [
        "Steal all 8 artifacts, then escape through the EXIT. Do not touch lasers, do not get caught.",
        "WASD / arrows = move     SHIFT = sneak (quiet, harder to spot)",
        "E = collect an artifact (the exit door only opens the game once all 8 are in your bag)",
        "Q = camera + laser jammer (8s)     F = speed boots (6s)",
        "G = throw a distraction, guards go to check the noise",
        "Running makes noise guards can hear. Guards search after losing you.",
        "Rare: The Phantom Emerald is inside blinking lasers (bonus, 3000)",
        "M = sound     ESC = pause     H = close this help",
    ]
    for i, line in enumerate(lines):
        draw_text(surf, line, (box.x + 35, box.y + 90 + i * 40), FONT, WHITE)
