"""The game flow: difficulty, restart, keyboard / mouse input, the per-frame update and the main loop."""
import pygame
import state as st
from settings import ALL_CAMS, DIFFS, DIFF_NAMES, DUTY_ORDER, FPS, GOLD_2, H, RED, W, WHITE, WORLD_H, WORLD_W
from core import BIG, HUGE, clock, screen
from utils import clamp, dist, draw_text
from viewport import camera
from sound import music_start, sfx, toggle_sound
from world import artifacts
from security import camera_sees_player, laser_tripped
from actions import BUST_TEXT, all_stolen, at_exit, collect_nearby, compute_result, start_bust, start_win, throw_distraction, use_boots, use_jammer
from render import can_see_pos, draw_fog, draw_lasers, draw_lures, draw_minimap, draw_player, draw_world, fogmap
from entities import Player, guards
from hud import draw_gadgets, draw_help, draw_overlay_message, draw_red_alarm, draw_result, draw_toasts, draw_ui
from menus import diff_back_rect, diff_card_rect, diff_play_rect, draw_cursor, draw_intro, draw_menu, intro_play_rect, mute_rect


MAX_FRAME_DT = .1   # longest frame we simulate (below 10 FPS the game slows down)
STEP_DT = .033      # longest single simulation step


def apply_difficulty():
    st.DIFF = DIFFS[st.diff_name]
    st.HEAR_R = st.DIFF["hear"]
    st.security_cams = ALL_CAMS[:st.DIFF["cams"]]
    st.time_total = float(st.DIFF["time"])
    on_duty = st.DIFF.get("guards", len(guards))
    # spread the duty guards over the museum instead of just taking the first N
    duty = set(DUTY_ORDER[:on_duty])
    for g in guards:
        g.active = g.name in duty
        g.react = st.DIFF.get("react", 1.0)
        g.vision_range = 520 * st.DIFF["vis"]
        g.spd = st.DIFF["spd"]
    st.active_guards = [g for g in guards if g.active]


def reset_game():
    """Start a fresh run with the difficulty chosen in st.diff_name."""
    apply_difficulty()
    st.player = Player()
    st.time_left = st.time_total
    st.game_over = False; st.victory = False; st.flash = 0; st.particles = []
    st.bust_t = 0.0; st.cam_seen_t = 0.0; st.end_t = 0.0; st.confetti.clear()
    st.spotted = False; st.jam_t = 0.0; st.boots_t = 0.0; st.lures = []; st.laser_cd = 0.0; st.alarm_t = 0.0
    st.step_t = 0.0
    st.result = None; st.fail_reason = ''
    st.paused = False; st.show_help = False
    st.toasts.clear()
    st.gad["jam"], st.gad["boots"], st.gad["dist"] = st.DIFF["jam"], st.DIFF["boots"], st.DIFF["dist"]
    for a in artifacts:
        a["taken"] = False
        a["value"] = a["base"]
    for g in guards:
        g.pos = g.home.copy(); g.i = 0; g.alert = 0; g.state = "patrol"; g.search_timer = 0; g.inv_t = 0
        g.angle = 0; g.last_seen = g.home.copy(); g.search_pts = None; g.moving = False; g.phase = 0.0
        g.path = None; g.repath_t = 0.0
    fogmap.fill((0, 0, 0, 255))
    camera.x = clamp(st.player.pos.x - W / 2, 0, WORLD_W - W)
    camera.y = clamp(st.player.pos.y - H / 2, 0, WORLD_H - H)


def handle_events():
    """Keyboard and mouse. Returns False when the player wants to quit."""
    running = True
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if st.intro:
                if mute_rect().inflate(16, 14).collidepoint(mx, my):
                    toggle_sound()
                elif intro_play_rect().inflate(30, 24).collidepoint(mx, my):
                    st.intro = False; sfx("click")
            elif st.menu:
                if mute_rect().inflate(16, 14).collidepoint(mx, my):
                    toggle_sound()
                elif diff_play_rect().inflate(30, 24).collidepoint(mx, my):
                    st.menu = False; reset_game(); sfx("confirm")
                elif diff_back_rect().inflate(30, 24).collidepoint(mx, my):
                    st.intro = True; sfx("click")
                else:
                    for i, n in enumerate(DIFF_NAMES):
                        if diff_card_rect(i).collidepoint(mx, my):
                            st.diff_name = n; sfx("hover")
                            break
        elif event.type == pygame.KEYDOWN:
            k = event.key
            if st.intro:
                if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    st.intro = False; sfx("click")
                elif k == pygame.K_m:
                    toggle_sound()
                elif k == pygame.K_ESCAPE:
                    running = False
                continue
            if st.menu:
                if k in (pygame.K_LEFT, pygame.K_a):
                    st.diff_name = DIFF_NAMES[(DIFF_NAMES.index(st.diff_name) - 1) % 3]; sfx("hover")
                elif k in (pygame.K_RIGHT, pygame.K_d):
                    st.diff_name = DIFF_NAMES[(DIFF_NAMES.index(st.diff_name) + 1) % 3]; sfx("hover")
                elif k in (pygame.K_1, pygame.K_2, pygame.K_3):
                    st.diff_name = DIFF_NAMES[k - pygame.K_1]; sfx("hover")
                elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                    st.menu = False; reset_game(); sfx("confirm")
                elif k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    st.intro = True; sfx("click")
                elif k == pygame.K_m:
                    toggle_sound()
                continue
            over = st.game_over or st.victory
            if st.bust_t > 0 and k != pygame.K_m:
                continue
            if k == pygame.K_m:
                toggle_sound()
            elif k == pygame.K_ESCAPE and not over:
                st.paused = not st.paused
            elif k == pygame.K_h:
                st.show_help = not st.show_help
            elif k == pygame.K_e and not st.paused and not over:
                collect_nearby()
            elif k == pygame.K_q and not st.paused and not over: use_jammer()
            elif k == pygame.K_f and not st.paused and not over: use_boots()
            elif k == pygame.K_g and not st.paused and not over: throw_distraction()
            elif k == pygame.K_RETURN and over:
                st.menu = True
            elif k == pygame.K_r and over:
                reset_game()
    return running


def update_play(dt):
    """One frame of the running game: timers, player, guards, cameras, lasers, win / lose checks."""
    st.time_left -= dt
    st.jam_t = max(0, st.jam_t - dt); st.boots_t = max(0, st.boots_t - dt)
    st.laser_cd = max(0, st.laser_cd - dt); st.alarm_t = max(0, st.alarm_t - dt)
    for l in st.lures: l["t"] -= dt
    st.lures[:] = [l for l in st.lures if l["t"] > 0]
    keys = pygame.key.get_pressed()
    if st.bust_t <= 0:
        st.player.update(dt, keys)
    for g in st.active_guards:
        g.update(dt)
    # footsteps: sneak and walk use different sounds, and every step is a
    # slightly different sample so it never sounds like a metronome
    if st.player.moving and st.bust_t <= 0:
        st.step_t -= dt
        if st.step_t <= 0:
            sfx("step_soft" if st.player.sneaking else "step")
            st.step_t = .52 if st.player.sneaking else .31
            if st.boots_t > 0:
                st.step_t *= .82
    # security cameras alert the nearest police
    seen_by = camera_sees_player()
    if seen_by:
        rate = .35 if st.player.sneaking else 1.2
        near = sorted(st.active_guards, key=lambda g: dist(g.pos, st.player.pos))[:2]
        for g in near:
            g.alert = min(1, g.alert + (rate + .25) * st.DIFF["detect"] * dt)
            g.last_seen = st.player.pos.copy()
        st.cam_seen_t += dt * st.DIFF["detect"] * (.5 if st.player.sneaking else 1)
        if st.cam_seen_t > 1.2:
            start_bust("camera")
    else:
        st.cam_seen_t = max(0, st.cam_seen_t - dt)
    # laser vault
    if st.laser_cd <= 0 and laser_tripped():
        st.laser_cd = 3.0; sfx("laser")
        start_bust("laser")

    # caught by guard
    for g in st.active_guards:
        if dist(g.pos, st.player.pos) < 28 and g.alert > .55:
            st.player.health -= 320 * dt
            st.flash = .12

    if st.player.health <= 0:
        start_bust("caught")
    if st.bust_t > 0:
        st.bust_t -= dt
        for g in st.active_guards:
            g.alert = 1.0
        if st.alarm_t <= 0:
            sfx("alarm"); st.alarm_t = 1
        if st.bust_t <= 0:
            st.game_over = True
    if all_stolen() and at_exit():
        start_win()
    if st.time_left <= 0 and not st.game_over and st.bust_t <= 0:
        st.game_over = True
        st.fail_reason = "time"

    camera.update()
    for p in st.particles:
        p.update(dt)
    st.particles[:] = [p for p in st.particles if p.life > 0]


def update_end_state(dt):
    """Result screen bookkeeping and the confetti that falls after a win."""
    if (st.game_over or st.victory) and st.result is None:
        compute_result()
    if st.game_over or st.victory:
        st.end_t += dt
    for c in st.confetti:
        c[0] += c[2] * dt; c[1] += c[3] * dt
        if c[1] > H:
            c[1] = -10


def draw_frame(dt):
    """Draw the museum, then every layer on top of it (fog, HUD, overlays)."""
    draw_world(screen)
    draw_lasers(screen)
    draw_lures(screen)
    for g in st.active_guards:
        if can_see_pos(g.pos):
            g.draw(screen, camera)
    draw_player(screen)
    for p in st.particles:
        p.draw(screen, camera)
    draw_fog(screen)
    draw_ui(screen)
    draw_gadgets(screen)
    draw_minimap(screen)
    draw_toasts(screen, dt)
    if st.paused:
        draw_overlay_message(screen,"PAUSED","Press ESC to continue",GOLD_2)

    if st.bust_t > 0:
        draw_red_alarm(screen, 1.0)
        draw_text(screen, "ALARM!", (W // 2, 200), HUGE, RED, "center")
        draw_text(screen, BUST_TEXT[st.fail_reason], (W // 2, 270), BIG, WHITE, "center")
    elif st.game_over and st.fail_reason != "time":
        draw_red_alarm(screen, 0.4)
    if st.victory and st.end_t < 2.5:
        draw_text(screen, "YOU ARE THE WINNER!", (W // 2, H // 2), HUGE, GOLD_2, "center")
    if (st.game_over or st.victory) and st.result is not None and (st.game_over or st.end_t >= 2.5):
        draw_result(screen)
    for c in st.confetti:
        pygame.draw.rect(screen, c[4], (int(c[0]), int(c[1]), 8, 12))
    if st.show_help:
        draw_help(screen)

    if st.flash > 0:
        st.flash -= dt
        f = pygame.Surface((W,H),pygame.SRCALPHA)
        f.fill((255,220,100,max(0,min(255,int(70*st.flash/.25)))))
        screen.blit(f,(0,0))


def run_game():
    """Runs the game: every frame it reads keys, updates the world, then draws it."""
    apply_difficulty()
    st.time_left = st.time_total
    running = True
    while running:
        dt = min(clock.tick(FPS)/1000.0, MAX_FRAME_DT)
        music_start()

        running = handle_events()

        if st.intro:
            draw_intro(screen)
            draw_cursor(screen)
            pygame.display.flip()
            continue

        if st.menu:
            draw_menu(screen)
            draw_cursor(screen)
            pygame.display.flip()
            continue
        if not st.paused and not st.game_over and not st.victory:
            # a slow frame is played as several small steps, so nothing walks through a wall
            # and the timer keeps real time
            left = dt
            while left > 1e-9 and not st.game_over and not st.victory:
                step = min(left, STEP_DT)
                update_play(step)
                left -= step

        update_end_state(dt)
        draw_frame(dt)
        pygame.display.flip()
