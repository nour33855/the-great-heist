"""The title screen (with the thief / police duel) and the difficulty picker."""
import math
import pygame
import random
import state as st
from settings import DIFFS, DIFF_NAMES, GOLD, GOLD_2, H, W
from core import FONT, MED, SMALL, get_font
from assets import load_asset
from utils import clamp, diamond, draw_text, panel


_menu_rnd = random.Random(7)


_bg_surf = None


_beam_surf = None


_dust_spr = None


_soft_cache = {}


# drifting dust in the light beams
_dust = [(_menu_rnd.uniform(0, W), _menu_rnd.uniform(0, H), _menu_rnd.uniform(.5, 1.6),
            _menu_rnd.randint(55, 165)) for _ in range(48)]


def soft_glow(radius, color, alpha=120):
    """A cached round glow for additive blits.

    Additive blits add the raw RGB and ignore per-pixel alpha, so the falloff is
    baked into the colours here instead of into an alpha channel.
    """
    key = (radius, color, alpha)
    g = _soft_cache.get(key)
    if g is None:
        g = pygame.Surface((radius * 2, radius * 2))
        g.fill((0, 0, 0))
        for i in range(radius, 0, -2):
            k = (1.0 - i / radius) ** 2 * (alpha / 255.0)
            pygame.draw.circle(g, (int(color[0] * k), int(color[1] * k),
                                   int(color[2] * k)), (radius, radius), i)
        _soft_cache[key] = g
    return g


def _backdrop_surf():
    global _bg_surf
    if _bg_surf is None:
        s = pygame.Surface((W, H))
        for y in range(H):
            k = y / (H - 1)
            s.fill((int(11 + 13 * k), int(10 + 9 * k), int(15 + 14 * k)), (0, y, W, 1))
        _bg_surf = s
    return _bg_surf


def _beam():
    global _beam_surf
    if _beam_surf is None:
        s = pygame.Surface((640, H))
        s.fill((0, 0, 0))
        steps = 26
        for i in range(steps):
            k = i / (steps - 1.0)
            w0 = int(64 - 42 * k)
            w1 = int(330 - 250 * k)
            shade = k * k
            pygame.draw.polygon(s, (int(50 * shade), int(42 * shade), int(30 * shade)),
                                [(320 - w0, 0), (320 + w0, 0), (320 + w1, H), (320 - w1, H)])
        _beam_surf = s
    return _beam_surf


def _dust_sprite():
    global _dust_spr
    if _dust_spr is None:
        s = pygame.Surface((10, 10), pygame.SRCALPHA)
        for r in range(5, 0, -1):
            pygame.draw.circle(s, (255, 238, 196, 26 + 16 * (5 - r)), (5, 5), r)
        _dust_spr = s
    return _dust_spr


def draw_menu_backdrop(surf, t):
    """Shared menu background: dark hall, two sweeping light beams, drifting dust."""
    surf.blit(_backdrop_surf(), (0, 0))
    beam = _beam()
    for i in range(2):
        x = int(-150 + 880 * i + 140 * math.sin(t * .22 + i * 2.2))
        surf.blit(beam, (x, 0), special_flags=pygame.BLEND_RGBA_ADD)
    haze = soft_glow(320, (210, 165, 80), 46)
    surf.blit(haze, (W // 2 - 320, 250 - 320), special_flags=pygame.BLEND_RGBA_ADD)
    floor_light = soft_glow(520, (86, 64, 40), 80)
    surf.blit(floor_light, (W // 2 - 520, H - 430), special_flags=pygame.BLEND_RGBA_ADD)
    d = _dust_sprite()
    for (x0, y0, sp, al) in _dust:
        x = int((x0 + math.sin(t * sp * .7 + y0) * 30) % W)
        y = int((y0 - t * sp * 16) % H)
        d.set_alpha(al)
        surf.blit(d, (x, y))


def menu_frame(surf):
    frame = pygame.Rect(26, 22, W - 52, H - 44)
    pygame.draw.rect(surf, (92, 70, 34), frame, 2, border_radius=16)
    pygame.draw.rect(surf, (36, 28, 16), frame.inflate(-10, -10), 1, border_radius=12)
    for cx, cy in (frame.topleft, frame.topright, frame.bottomleft, frame.bottomright):
        diamond(surf, (cx, cy), 10, GOLD)
        diamond(surf, (cx, cy), 4, GOLD_2)


def ui_button(surf, rect, label, font, t, hover=False, icon=True):
    """Gold button with a soft glow and a play triangle."""
    if hover:
        g = soft_glow(int(rect.w * .8), (255, 205, 110), 150)
        surf.blit(g, (rect.centerx - g.get_width() // 2, rect.centery - g.get_height() // 2),
                    special_flags=pygame.BLEND_RGBA_ADD)
    pygame.draw.rect(surf, (6, 6, 8), rect.move(0, 6), border_radius=rect.h // 2)
    pygame.draw.rect(surf, (78, 60, 26) if hover else (46, 37, 19), rect, border_radius=rect.h // 2)
    pygame.draw.rect(surf, GOLD_2 if hover else GOLD, rect, 2, border_radius=rect.h // 2)
    pygame.draw.rect(surf, (18, 14, 9), rect.inflate(-12, -12), 1, border_radius=(rect.h - 12) // 2)
    tw = font.size(label)[0]
    if icon:
        cx = rect.centerx - tw // 2 - 26
        cy = rect.centery
        pygame.draw.polygon(surf, GOLD_2 if hover else GOLD,
                            [(cx - 9, cy - 13), (cx - 9, cy + 13), (cx + 13, cy)])
    draw_text(surf, label, (rect.centerx + (8 if icon else 0), rect.centery), font,
                (255, 236, 176) if hover else GOLD_2, "center")


# ---- intro screen ----


_INTRO_PLAY = pygame.Rect(0, 0, 330, 84)


def intro_play_rect():
    r = _INTRO_PLAY.copy()
    r.center = (W // 2, 528)
    return r


def draw_duel(surf, t):
    """Thief and officer face off: they lunge, clash on a big X, then recoil. Loops forever."""
    period = 2.9
    p = (t % period) / period
    if p < .28:
        lung = 0.0
    elif p < .44:
        lung = (p - .28) / .16
    elif p < .56:
        lung = 1.0
    elif p < .78:
        lung = 1.0 - (p - .56) / .22
    else:
        lung = 0.0
    lung = lung * lung * (3 - 2 * lung)
    cx, cy = W // 2, 384
    shake = int(7 * max(0.0, 1 - (p - .44) / .26) * math.sin(t * 80)) if .44 <= p <= .70 else 0
    tx = cx - 232 + int(lung * 68) + shake
    px = cx + 232 - int(lung * 68) + shake
    bob = math.sin(t * 2.6) * 4
    th = load_asset("player.png", (152, 172))
    po = load_asset("police.png", (152, 172))
    for x, col in ((tx, (255, 210, 130)), (px, (150, 190, 255))):
        surf.blit(soft_glow(110, col, 90), (x - 110, cy - 40), special_flags=pygame.BLEND_RGBA_ADD)
        sh = pygame.Surface((132, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 135), sh.get_rect())
        surf.blit(sh, (x - 66, cy + 62))
    if th:
        surf.blit(th, (tx - 76, cy - 88 + int(bob)))
    if po:
        surf.blit(pygame.transform.flip(po, True, False), (px - 76, cy - 88 - int(bob)))
    # the clash
    if .40 <= p <= .78:
        grow = min(1.0, (p - .40) / .09)
        fade = max(0.0, 1.0 - max(0.0, p - .52) / .26)
        size = int(60 * grow + 10)
        a = int(235 * fade)
        if a > 6:
            x = pygame.Surface((size * 2 + 10, size * 2 + 10), pygame.SRCALPHA)
            w = max(5, int(13 * grow))
            for col, ww in (((255, 96, 74, a), w), ((255, 236, 198, a), max(1, w // 3))):
                pygame.draw.line(x, col, (5, 5), (size * 2 + 5, size * 2 + 5), ww)
                pygame.draw.line(x, col, (size * 2 + 5, 5), (5, size * 2 + 5), ww)
            surf.blit(x, (cx - size - 5 + shake, cy - size - 5))
        if p < .52:
            k = (p - .40) / .12
            g = soft_glow(170, (255, 130, 80), int(210 * (1 - k)))
            surf.blit(g, (cx - 150, cy - 150), special_flags=pygame.BLEND_RGBA_ADD)
        if .42 <= p <= .64:
            kk = (p - .42) / .22
            for i in range(8):
                a2 = i * math.tau / 8 + .35
                r0 = 44 + 140 * kk
                r1 = r0 + 30 * (1 - kk)
                pygame.draw.line(surf, (255, 205, 155),
                                 (cx + math.cos(a2) * r0, cy + math.sin(a2) * r0),
                                 (cx + math.cos(a2) * r1, cy + math.sin(a2) * r1), 2)
        if .44 <= p <= .64:
            k = (p - .44) / .20
            red = pygame.Surface((W, H), pygame.SRCALPHA)
            red.fill((180, 26, 22, int(46 * (1 - k))))
            surf.blit(red, (0, 0))


def draw_cursor(surf):
    """Small dot at the real mouse position, so a click offset is visible."""
    try:
        mx, my = pygame.mouse.get_pos()
    except Exception:
        return
    pygame.draw.circle(surf, (10, 10, 12), (mx, my), 6)
    pygame.draw.circle(surf, (255, 226, 140), (mx, my), 4)
    pygame.draw.circle(surf, (255, 255, 255), (mx, my), 1)


def mute_rect():
    return pygame.Rect(W - 190, 34, 158, 46)


def draw_mute(surf):
    """Speaker pill: click it (or press M) to mute / unmute. The choice is remembered."""
    r = mute_rect()
    hov = r.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(surf, (6, 6, 8), r.move(0, 4), border_radius=r.h // 2)
    pygame.draw.rect(surf, (40, 33, 20) if hov else (26, 23, 18), r, border_radius=r.h // 2)
    pygame.draw.rect(surf, GOLD_2 if hov else (96, 78, 40), r, 2, border_radius=r.h // 2)
    cx, cy = r.x + 30, r.centery
    body = [(cx - 13, cy - 6), (cx - 5, cy - 6), (cx + 5, cy - 15),
            (cx + 5, cy + 15), (cx - 5, cy + 6), (cx - 13, cy + 6)]
    col = GOLD_2 if st.SND_ON else (128, 122, 112)
    pygame.draw.polygon(surf, col, body)
    if st.SND_ON:
        for rad in (10, 17):
            pygame.draw.arc(surf, col, (cx + 1 - rad, cy - rad, rad * 2, rad * 2),
                            -0.9, 0.9, 2)
    else:
        pygame.draw.line(surf, (198, 88, 70), (cx + 12, cy - 9), (cx + 26, cy + 9), 3)
        pygame.draw.line(surf, (198, 88, 70), (cx + 26, cy - 9), (cx + 12, cy + 9), 3)
    draw_text(surf, "SOUND ON" if st.SND_ON else "MUTED",
                (r.x + 92, cy), SMALL, GOLD_2 if st.SND_ON else (168, 160, 148), "center")


def draw_intro(surf):
    t = pygame.time.get_ticks() / 1000.0
    draw_menu_backdrop(surf, t)
    menu_frame(surf)
    draw_text(surf, "M   U   S   E   U   M       R   O   B   B   E   R   Y",
              (W // 2, 104), SMALL, (176, 168, 152), "center")
    tf = get_font("georgia", 86, bold=True)
    surf.blit(soft_glow(430, (255, 200, 95), 72), (W // 2 - 430, 172 - 430),
                special_flags=pygame.BLEND_RGBA_ADD)
    draw_text(surf, "THE GREAT HEIST", (W // 2 + 3, 177), tf, (32, 22, 9), "center")
    draw_text(surf, "THE GREAT HEIST", (W // 2, 174), tf, GOLD_2, "center")
    y = 238
    pygame.draw.line(surf, (118, 90, 42), (W // 2 - 258, y), (W // 2 - 24, y), 2)
    pygame.draw.line(surf, (118, 90, 42), (W // 2 + 24, y), (W // 2 + 258, y), 2)
    diamond(surf, (W // 2, y), 8, GOLD_2)
    draw_text(surf, "Eight artifacts. One thief. No second chances.",
              (W // 2, 270), FONT, (198, 192, 180), "center")
    draw_duel(surf, t)
    r = intro_play_rect()
    ui_button(surf, r, "PLAY", get_font("georgia", 38, bold=True), t,
                hover=r.collidepoint(pygame.mouse.get_pos()))
    draw_text(surf, "click PLAY   or   press ENTER", (W // 2, r.bottom + 24), SMALL,
                (176, 170, 158), "center")
    draw_mute(surf)
    strip = pygame.Rect(W // 2 - 472, H - 98, 944, 42)
    panel(surf, strip, border=(66, 54, 38), alpha=150, radius=10)
    draw_text(surf, "WASD  move     SHIFT  sneak     E  steal     Q / F / G  gadgets     M  sound     ESC  pause",
              (W // 2, strip.centery), SMALL, (206, 198, 182), "center")


# ---- difficulty screen ----


_CARD_W, _CARD_H, _CARD_GAP = 330, 326, 30
_CARD_Y = 194


def diff_card_rect(i):
    total = _CARD_W * 3 + _CARD_GAP * 2
    x0 = (W - total) // 2
    return pygame.Rect(x0 + i * (_CARD_W + _CARD_GAP), _CARD_Y, _CARD_W, _CARD_H)


def diff_play_rect():
    r = pygame.Rect(0, 0, 300, 74)
    r.center = (W // 2, 588)
    return r


def diff_back_rect():
    return pygame.Rect(56, 44, 138, 46)


def draw_diff_badge(surf, kind, cx, cy, r, color):
    """A small emblem per difficulty: a feather, a gem, a skull."""
    pygame.draw.circle(surf, (16, 15, 19), (cx, cy), r)
    pygame.draw.circle(surf, color, (cx, cy), r, 2)
    if kind == "feather":
        pygame.draw.polygon(surf, color, [(cx - 2, cy + 16), (cx + 10, cy - 12),
                                            (cx + 4, cy + 2), (cx + 8, cy + 12)])
        pygame.draw.line(surf, color, (cx - 6, cy + 18), (cx + 6, cy - 8), 2)
    elif kind == "gem":
        pygame.draw.polygon(surf, color, [(cx, cy - 16), (cx + 14, cy - 2),
                                            (cx, cy + 17), (cx - 14, cy - 2)], 2)
        pygame.draw.line(surf, color, (cx - 14, cy - 2), (cx + 14, cy - 2), 2)
        pygame.draw.line(surf, color, (cx, cy - 16), (cx - 5, cy - 2), 1)
        pygame.draw.line(surf, color, (cx, cy - 16), (cx + 5, cy - 2), 1)
    else:
        pygame.draw.circle(surf, color, (cx, cy - 3), 13, 2)
        pygame.draw.circle(surf, color, (cx - 5, cy - 4), 3)
        pygame.draw.circle(surf, color, (cx + 5, cy - 4), 3)
        pygame.draw.line(surf, color, (cx - 7, cy + 12), (cx + 7, cy + 12), 2)
        pygame.draw.line(surf, color, (cx - 4, cy + 10), (cx - 4, cy + 15), 2)
        pygame.draw.line(surf, color, (cx + 4, cy + 10), (cx + 4, cy + 15), 2)


_DIFF_BADGE = {"Easy": "feather", "Normal": "gem", "Hard": "skull"}


def draw_diff_card(surf, i, t, mouse):
    n = DIFF_NAMES[i]
    d = DIFFS[n]
    base = diff_card_rect(i)
    sel = (n == st.diff_name)
    hov = base.collidepoint(mouse) and not sel
    r = base.move(0, -12 if sel else (-4 if hov else 0))
    if sel:
        surf.blit(soft_glow(240, (255, 205, 110), 105),
                    (r.centerx - 240, r.centery - 240), special_flags=pygame.BLEND_RGBA_ADD)
    border = GOLD_2 if sel else ((152, 132, 92) if hov else (74, 70, 66))
    panel(surf, r, border=border, alpha=248 if sel else (224 if hov else 206), radius=14)
    accent = GOLD_2 if sel else ((222, 206, 168) if hov else (176, 168, 150))
    draw_diff_badge(surf, _DIFF_BADGE[n], r.centerx, r.y + 56, 32, accent)
    draw_text(surf, n.upper(), (r.centerx, r.y + 106), MED, accent, "center")
    rows = (("GUARD SPEED", d["spd"] / 1.1), ("CAMERAS", d["cams"] / 9.0),
            ("AWARENESS", d["detect"] / 1.0))
    y = r.y + 140
    for label, v in rows:
        draw_text(surf, label, (r.x + 24, y - 4), SMALL, (168, 162, 152))
        bx = pygame.Rect(r.x + 152, y + 1, 154, 9)
        pygame.draw.rect(surf, (28, 28, 32), bx, border_radius=4)
        fw = max(8, int(bx.w * clamp(v, 0.06, 1.0)))
        pygame.draw.rect(surf, accent, (bx.x, bx.y, fw, bx.h), border_radius=4)
        y += 26
    draw_text(surf, "TIME  %d:%02d" % (d["time"] // 60, d["time"] % 60),
                (r.x + 24, y + 6), SMALL, (206, 198, 180))
    draw_text(surf, "SCORE  x%.1f" % d["mult"], (r.right - 24, y + 6), SMALL, (206, 198, 180), "topright")
    desc = get_font("arial", 14).render(d["desc"], True, (162, 156, 146))
    surf.blit(desc, desc.get_rect(center=(r.centerx, y + 44)))
    b = st.best.get(n, {})
    draw_text(surf, ("BEST  %s" % format(b["score"], ",")) if b.get("score") else "BEST  -",
                (r.centerx, r.bottom - 28), SMALL, (150, 144, 134), "center")
    if sel:
        rib = pygame.Rect(r.x + 60, r.y - 15, r.w - 120, 28)
        pygame.draw.rect(surf, GOLD_2, rib, border_radius=8)
        draw_text(surf, "SELECTED", rib.center, SMALL, (34, 24, 8), "center")


def draw_menu(surf):
    t = pygame.time.get_ticks() / 1000.0
    mouse = pygame.mouse.get_pos()
    draw_menu_backdrop(surf, t)
    menu_frame(surf)
    draw_text(surf, "SELECT  YOUR  DIFFICULTY", (W // 2, 118),
                get_font("georgia", 40, bold=True), GOLD_2, "center")
    y = 154
    pygame.draw.line(surf, (112, 86, 42), (W // 2 - 200, y), (W // 2 - 20, y), 2)
    pygame.draw.line(surf, (112, 86, 42), (W // 2 + 20, y), (W // 2 + 200, y), 2)
    diamond(surf, (W // 2, y), 7, GOLD_2)
    for i in range(3):
        draw_diff_card(surf, i, t, mouse)
    br = diff_back_rect()
    draw_mute(surf)
    hov = br.collidepoint(mouse)
    pygame.draw.rect(surf, (30, 26, 18) if hov else (18, 17, 20), br, border_radius=10)
    pygame.draw.rect(surf, GOLD if hov else (86, 76, 56), br, 2, border_radius=10)
    draw_text(surf, "<  BACK", br.center, SMALL, GOLD_2 if hov else (196, 188, 170), "center")
    pr = diff_play_rect()
    ui_button(surf, pr, "PLAY", get_font("georgia", 34, bold=True), t,
                hover=pr.collidepoint(mouse))
    draw_text(surf, "1 / 2 / 3  select      ENTER  start      ESC  back      M  sound",
              (W // 2, pr.bottom + 34), SMALL, (176, 170, 158), "center")
