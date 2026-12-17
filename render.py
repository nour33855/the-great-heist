"""Everything drawn inside the museum: floor, walls, cameras, people, valuables, fog of war, minimap."""
import math
import pygame
import state as st
from settings import BG, CAM_HALF, CAM_RANGE, CARPET, CARPET_EDGE, FOG_S, GOLD, GOLD_2, GREEN, GROUT, H, RED, STONE, STONE_2, VIS_R, W, WALL_FRONT, WALL_H, WALL_TOP, WORLD_H, WORLD_W
from core import MED
from assets import load_asset
from utils import diamond, dist, draw_text, has_line_of_sight, panel, world_to_screen, make_overlay
from viewport import camera
from world import EXIT_POS, RARE_POS, artifacts, decor, walls
from security import cam_angle, cameras_seeing_player, laser_sides
from actions import all_stolen


# ---------- cached light glows and the screen-edge vignette ----------


_glow_cache = {}


def glow(radius, color):
    key = (radius, color)
    if key not in _glow_cache:
        s = pygame.Surface((radius*2, radius*2))
        s.fill((0, 0, 0))
        for i in range(radius, 0, -2):
            k = 0.32 * (1 - i/radius) ** 2
            pygame.draw.circle(s, (int(color[0]*k), int(color[1]*k), int(color[2]*k)), (radius, radius), i)
        _glow_cache[key] = s
    return _glow_cache[key]


_vignette = None


def get_vignette():
    global _vignette
    if _vignette is None:
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        steps = 40
        for i in range(steps):
            a = int(34 * (1 - i/steps))
            r = pygame.Rect(0, 0, W, H).inflate(-i*14, -i*8)
            pygame.draw.rect(s, (0, 0, 0, a), r, 14, border_radius=40)
        _vignette = s
    return _vignette


# ---------- the museum ----------


def draw_floor(surf):
    surf.fill(BG)
    grid = 80
    tile = load_asset('floor_tile.png', (grid, grid))
    sx = int(camera.x // grid) * grid
    sy = int(camera.y // grid) * grid
    for x in range(sx, int(camera.x)+W+grid, grid):
        for y in range(sy, int(camera.y)+H+grid, grid):
            r = pygame.Rect(x-camera.x, y-camera.y, grid, grid)
            shade = STONE if ((x//grid)+(y//grid)) % 2 else STONE_2
            if tile:
                surf.blit(tile, r)
                continue
            pygame.draw.rect(surf, shade, r)
            pygame.draw.rect(surf, GROUT, r, 1)
            c = r.center
            pygame.draw.polygon(surf, (shade[0]+8, shade[1]+7, shade[2]+5),
                                [(c[0], c[1]-14), (c[0]+14, c[1]), (c[0], c[1]+14), (c[0]-14, c[1])], 1)


def draw_walls(surf):
    view = surf.get_rect().inflate(120, 120)
    for wall in walls:
        r = pygame.Rect(wall.x-camera.x, wall.y-camera.y, wall.w, wall.h)
        if not r.colliderect(view):
            continue
        top = r.move(0, -WALL_H)
        front = pygame.Rect(r.x, top.bottom, r.w, WALL_H)
        pygame.draw.rect(surf, (0, 0, 0), front.move(5, 8))
        pygame.draw.rect(surf, WALL_FRONT, front)
        pygame.draw.line(surf, (30, 24, 18), front.topleft, front.topright, 1)
        if front.w > 40:
            for x in range(front.x+10, front.right-4, 46):
                pygame.draw.rect(surf, (150, 112, 58), (x, front.y+6, 14, 3))
        pygame.draw.rect(surf, WALL_TOP, top)
        pygame.draw.rect(surf, (168, 130, 74), top, 2)


def draw_rugs(surf):
    for x, y, w, h in [
        (170,120,760,260),(1160,120,880,270),(2280,120,760,280),
        (170,760,600,360),(1010,760,1180,350),(2450,760,580,350),
        (170,1430,760,450),(1120,1430,900,450),(2280,1430,760,450)]:
        rr = pygame.Rect(x-camera.x, y-camera.y, w, h)
        pygame.draw.rect(surf, CARPET, rr)
        pygame.draw.rect(surf, CARPET_EDGE, rr, 4)
        pygame.draw.rect(surf, (80, 22, 22), rr.inflate(-26, -26), 2)


def draw_security_cams(surf):
    seeing = cameras_seeing_player()
    for cx, cy, ang in st.security_cams:
        p = world_to_screen((cx, cy), camera)
        if not (-400 < p.x < W+400 and -400 < p.y < H+400):
            continue
        a = cam_angle(cx, cy, ang)
        tripped = (cx, cy) in seeing
        # vision cone on the floor, stops at walls
        if st.jam_t <= 0:
            layers = []
            for rad, al in ((1.0, 40), (0.7, 40), (0.4, 44)):
                pts = [p]
                for k in range(13):
                    aa = a - CAM_HALF + 2*CAM_HALF*k/12
                    pts.append(world_to_screen((cx+math.cos(aa)*CAM_RANGE*rad, cy+math.sin(aa)*CAM_RANGE*rad), camera))
                layers.append((pts, al))
            ov = make_overlay(layers[0][0])      # the biggest layer covers the other two
            if ov:
                cone, (ox, oy) = ov
                for pts, al in layers:
                    pygame.draw.polygon(cone, (255, 40, 40, al + (30 if tripped else 0)),
                                        [(x - ox, y - oy) for x, y in pts])
                surf.blit(cone, (ox, oy))
        # wall bracket + camera body
        d = pygame.Vector2(math.cos(a), math.sin(a))
        n = pygame.Vector2(-d.y, d.x)
        base = pygame.Vector2(p)
        mount = base - pygame.Vector2(math.cos(ang), math.sin(ang))*4
        pygame.draw.circle(surf, (20, 20, 24), (int(mount.x), int(mount.y)), 8)
        pygame.draw.circle(surf, (90, 90, 98), (int(mount.x), int(mount.y)), 8, 2)
        tip = base + d*22
        body = [base + n*7, base - n*7, tip - n*9, tip + n*9]
        pygame.draw.polygon(surf, (52, 54, 62), body)
        pygame.draw.polygon(surf, (150, 152, 162), body, 2)
        lens = base + d*22
        pygame.draw.circle(surf, (20, 20, 20), (int(lens.x), int(lens.y)), 6)
        blink = tripped or (pygame.time.get_ticks()//400) % 2 == 0
        pygame.draw.circle(surf, (90, 90, 96) if st.jam_t > 0 else ((255, 50, 50) if blink else (110, 20, 20)), (int(lens.x), int(lens.y)), 4)


# ---------- artifacts, people, display cases ----------


def draw_artifact_icon(surf, kind, cx, cy):
    img = load_asset(f'artifact_{kind+1}.png', (44, 44))
    if img:
        surf.blit(img, img.get_rect(center=(cx, cy)))
        return
    if kind == 0:   # crown
        pygame.draw.polygon(surf, GOLD, [(cx-14, cy+8), (cx-14, cy-8), (cx-7, cy), (cx, cy-12), (cx+7, cy), (cx+14, cy-8), (cx+14, cy+8)])
        pygame.draw.rect(surf, GOLD_2, (cx-14, cy+4, 28, 5))
        for dx, c in ((-14, RED), (0, (60, 140, 255)), (14, RED)):
            pygame.draw.circle(surf, c, (cx+dx, cy-9 if dx else cy-13), 3)
    elif kind == 1: # diamond
        pts = [(cx-14, cy-4), (cx-7, cy-12), (cx+7, cy-12), (cx+14, cy-4), (cx, cy+14)]
        pygame.draw.polygon(surf, (110, 200, 255), pts)
        pygame.draw.polygon(surf, (230, 250, 255), pts, 2)
        pygame.draw.line(surf, (230, 250, 255), (cx-14, cy-4), (cx+14, cy-4), 1)
    elif kind == 2: # mask
        pygame.draw.polygon(surf, GOLD, [(cx-12, cy-12), (cx+12, cy-12), (cx+14, cy+4), (cx+6, cy+14), (cx-6, cy+14), (cx-14, cy+4)])
        for i in range(-1, 2, 2):
            pygame.draw.rect(surf, (30, 60, 140), (cx+i*7-3, cy-4, 6, 3))
        pygame.draw.rect(surf, (30, 60, 140), (cx-12, cy-12, 24, 3))
    elif kind == 3: # vase
        pygame.draw.ellipse(surf, (200, 120, 60), (cx-12, cy-8, 24, 22))
        pygame.draw.rect(surf, (200, 120, 60), (cx-5, cy-14, 10, 9))
        pygame.draw.rect(surf, GOLD_2, (cx-12, cy, 24, 3))
    elif kind == 4: # statue
        pygame.draw.circle(surf, GOLD_2, (cx, cy-9), 5)
        pygame.draw.rect(surf, GOLD, (cx-6, cy-4, 12, 18), border_radius=4)
        pygame.draw.rect(surf, GOLD, (cx-12, cy-3, 24, 4))
    elif kind == 5: # necklace
        pygame.draw.arc(surf, GOLD_2, (cx-14, cy-14, 28, 26), math.pi, math.tau, 3)
        pygame.draw.circle(surf, (220, 30, 60), (cx, cy+9), 6)
    elif kind == 6: # scepter
        pygame.draw.line(surf, GOLD, (cx-12, cy+12), (cx+8, cy-8), 4)
        pygame.draw.circle(surf, (40, 220, 120), (cx+10, cy-10), 7)
    else:           # painting
        pygame.draw.rect(surf, GOLD, (cx-15, cy-12, 30, 24), border_radius=2)
        pygame.draw.rect(surf, (70, 110, 150), (cx-11, cy-8, 22, 16))
        pygame.draw.polygon(surf, (50, 90, 60), [(cx-11, cy+8), (cx-2, cy-2), (cx+11, cy+8)])


def draw_person(surf, p, shirt, pants, skin, facing, phase, moving, ring=None, kind="thief"):
    x, y = int(p.x), int(p.y)
    side = 1 if math.cos(facing) >= 0 else -1
    spr = load_asset('player.png' if kind == 'thief' else 'police.png', (56, 84))
    if spr:
        if ring:
            pygame.draw.ellipse(surf, ring, (x-26, y+2, 52, 24), 3)
        if side < 0:
            spr = pygame.transform.flip(spr, True, False)
        bob = int(abs(math.sin(phase))*3) if moving else 0
        surf.blit(spr, (x-28, y+18-84-bob))
        return
    if ring:
        pygame.draw.ellipse(surf, ring, (x-26, y+2, 52, 24), 3)
    pygame.draw.ellipse(surf, (0, 0, 0), (x-15, y+8, 30, 12))
    sw = math.sin(phase) * 7 if moving else 0
    # legs
    pygame.draw.rect(surf, pants, (x-8, y+2+max(0, -sw)*0.3, 7, 15+sw), border_radius=3)
    pygame.draw.rect(surf, pants, (x+1, y+2+max(0, sw)*0.3, 7, 15-sw), border_radius=3)
    pygame.draw.rect(surf, (15, 15, 18), (x-9, y+15+sw, 9, 4), border_radius=2)
    pygame.draw.rect(surf, (15, 15, 18), (x, y+15-sw, 9, 4), border_radius=2)
    # arms (behind torso)
    pygame.draw.rect(surf, shirt, (x-15, y-14-sw*0.4, 5, 15), border_radius=3)
    pygame.draw.rect(surf, shirt, (x+10, y-14+sw*0.4, 5, 15), border_radius=3)
    # torso
    pygame.draw.rect(surf, shirt, (x-10, y-16, 20, 22), border_radius=6)
    pygame.draw.rect(surf, (20, 20, 24), (x-10, y+1, 20, 3))
    # head
    pygame.draw.circle(surf, skin, (x, y-24), 9)
    if kind == "thief":
        pygame.draw.circle(surf, shirt, (x, y-25), 10)                # hood
        pygame.draw.rect(surf, (8, 8, 10), (x-7, y-27, 14, 7), border_radius=3)  # mask
        pygame.draw.circle(surf, (220, 230, 255), (x+side*3-2, y-24), 1)
        pygame.draw.circle(surf, (220, 230, 255), (x+side*3+3, y-24), 1)
        pygame.draw.rect(surf, (200, 150, 40), (x+9*side-3, y-6, 7, 9), border_radius=2)  # loot bag
    else:
        pygame.draw.rect(surf, (18, 28, 62), (x-10, y-35, 20, 8), border_radius=3)   # cap
        pygame.draw.rect(surf, (10, 14, 30), (x-12 if side < 0 else x-6, y-29, 18, 3))  # peak
        pygame.draw.circle(surf, GOLD_2, (x, y-32), 3)                                 # badge
        pygame.draw.circle(surf, (20, 20, 24), (x+side*3-2, y-23), 1)
        pygame.draw.circle(surf, (20, 20, 24), (x+side*3+3, y-23), 1)
        pygame.draw.circle(surf, GOLD_2, (x-5, y-9), 2)                                # chest badge


def draw_cases(surf):
    for kind, r0 in decor:
        r = pygame.Rect(r0.x-camera.x, r0.y-camera.y, r0.w, r0.h)
        if not r.colliderect(surf.get_rect().inflate(80, 80)):
            continue
        if kind == "case":
            pygame.draw.rect(surf, (0, 0, 0), r.move(4, 6).inflate(6, 0), border_radius=4)
            base = pygame.Rect(r.x, r.bottom-18, r.w, 18)
            pygame.draw.rect(surf, (52, 36, 26), base, border_radius=3)
            pygame.draw.rect(surf, (150, 110, 56), base, 2, border_radius=3)
            glass = pygame.Rect(r.x+3, r.y-14, r.w-6, r.h-6)
            gs = pygame.Surface(glass.size, pygame.SRCALPHA); gs.fill((150, 200, 230, 45))
            surf.blit(gs, glass)
            pygame.draw.rect(surf, (190, 215, 230), glass, 2, border_radius=3)
            pygame.draw.ellipse(surf, (150, 150, 150), (glass.centerx-9, glass.centery, 18, 14))  # cheap exhibit
        else:
            c = r.center
            pygame.draw.ellipse(surf, (0, 0, 0), (c[0]-12, c[1]+2, 28, 12))
            pygame.draw.rect(surf, (128, 108, 82), (c[0]-9, c[1]-34, 18, 38))
            pygame.draw.rect(surf, (168, 144, 108), (c[0]-9, c[1]-34, 7, 38))
            pygame.draw.rect(surf, (178, 150, 100), (c[0]-13, c[1]-38, 26, 7), border_radius=2)
            pygame.draw.rect(surf, (80, 64, 48), (c[0]-13, c[1]+1, 26, 6), border_radius=2)


def draw_valuables(surf):
    t = pygame.time.get_ticks()/1000
    for a in artifacts:
        if a["taken"]:
            continue
        p = world_to_screen(a["pos"], camera)
        if not (-60 < p.x < W+60 and -80 < p.y < H+60):
            continue
        surf.blit(glow(70, (255, 200, 90)), (p.x-70, p.y-70), special_flags=pygame.BLEND_RGB_ADD)
        ped = pygame.Rect(p.x-26, p.y+4, 52, 26)
        pygame.draw.rect(surf, (0, 0, 0), ped.move(4, 5), border_radius=4)
        pygame.draw.rect(surf, (60, 42, 30), ped, border_radius=4)
        pygame.draw.rect(surf, (190, 140, 66), ped, 2, border_radius=4)
        gl = pygame.Rect(p.x-24, p.y-32, 48, 40)
        gs = pygame.Surface(gl.size, pygame.SRCALPHA); gs.fill((170, 215, 240, 50)); surf.blit(gs, gl)
        if a.get("rare"): draw_rare(surf, pygame.Vector2(p.x, p.y-8), t)
        else: draw_artifact_icon(surf, a["kind"], int(p.x), int(p.y-12))
        pygame.draw.rect(surf, (200, 225, 240), gl, 2, border_radius=3)
        bob = math.sin(t*3 + a["pos"].x)*3
        d = [(p.x, p.y-62+bob), (p.x+9, p.y-53+bob), (p.x, p.y-44+bob), (p.x-9, p.y-53+bob)]
        pygame.draw.polygon(surf, (255, 205, 60), d)
        pygame.draw.polygon(surf, (255, 240, 170), d, 2)


def draw_rare(surf, p, t):
    surf.blit(glow(80, (200, 90, 255)), (p.x - 80, p.y - 90), special_flags=pygame.BLEND_RGB_ADD)
    g = [(p.x, p.y - 36), (p.x + 18, p.y - 18), (p.x + 10, p.y + 4), (p.x - 10, p.y + 4), (p.x - 18, p.y - 18)]
    pygame.draw.polygon(surf, (60, 220, 150), g)
    pygame.draw.polygon(surf, (190, 255, 220), g, 2)
    pygame.draw.polygon(surf, (150, 255, 200), [g[0], g[1], (p.x, p.y - 18)])
    pygame.draw.polygon(surf, (30, 150, 100), [g[4], g[3], (p.x, p.y - 18)])


# ----- lasers -----
def draw_lasers(surf):
    c = world_to_screen(RARE_POS, camera)
    if not (-300 < c.x < W + 300 and -300 < c.y < H + 300):
        return
    for a, b, on in laser_sides():
        pa = world_to_screen(a, camera); pb = world_to_screen(b, camera)
        if st.jam_t > 0:
            pygame.draw.line(surf, (90, 90, 100), pa, pb, 1)
        elif on:
            ov = make_overlay([pa, pb], pad=8)
            if ov:
                gl, (ox, oy) = ov
                pygame.draw.line(gl, (255, 40, 60, 70), (pa.x - ox, pa.y - oy), (pb.x - ox, pb.y - oy), 9)
                surf.blit(gl, (ox, oy))
            pygame.draw.line(surf, (255, 70, 90), pa, pb, 3)
            pygame.draw.line(surf, (255, 220, 220), pa, pb, 1)
        else:
            pygame.draw.line(surf, (120, 50, 60), pa, pb, 1)
    for a, b, on in laser_sides():
        pa = world_to_screen(a, camera)
        pygame.draw.circle(surf, (40, 40, 46), (int(pa.x), int(pa.y)), 7)
        pygame.draw.circle(surf, (255, 60, 70) if st.jam_t <= 0 else (100, 100, 100), (int(pa.x), int(pa.y)), 4)


def draw_lures(surf):
    t = pygame.time.get_ticks() / 1000.0
    for l in st.lures:
        p = world_to_screen(l["pos"], camera)
        for k in range(3):
            rr = int(((t * 60 + k * 22) % 66))
            pygame.draw.circle(surf, (255, 230, 120), (int(p.x), int(p.y)), rr, 1)
        pygame.draw.circle(surf, (230, 190, 60), (int(p.x), int(p.y)), 6)
        pygame.draw.circle(surf, (255, 240, 170), (int(p.x), int(p.y)), 6, 1)


def draw_world(surf):
    draw_floor(surf)
    draw_rugs(surf)
    ep = world_to_screen(EXIT_POS, camera)
    pad = pygame.Rect(ep.x-40, ep.y+28, 80, 60)
    pygame.draw.rect(surf, (60, 170, 70), pad, border_radius=6)
    pygame.draw.polygon(surf, (180, 255, 150), [(pad.centerx, pad.y+8), (pad.x+14, pad.y+32), (pad.x+32, pad.y+32), (pad.x+32, pad.bottom-8), (pad.right-32, pad.bottom-8), (pad.right-32, pad.y+32), (pad.right-14, pad.y+32)])
    door = pygame.Rect(ep.x-60, ep.y-44, 120, 70)
    pygame.draw.rect(surf, (22, 50, 30), door, border_radius=6)
    pygame.draw.rect(surf, GREEN, door, 3, border_radius=6)
    draw_text(surf, "EXIT", door.center, MED, (120, 255, 140), "center")
    surf.blit(glow(120, (80, 255, 120)), (ep.x-120, ep.y-90), special_flags=pygame.BLEND_RGB_ADD)
    if all_stolen():
        surf.blit(glow(170, (110, 255, 130)), (ep.x-170, ep.y-130), special_flags=pygame.BLEND_RGB_ADD)
    draw_walls(surf)
    draw_cases(surf)
    draw_valuables(surf)
    draw_security_cams(surf)


def draw_player(surf):
    pp = world_to_screen(st.player.pos, camera)
    draw_person(surf, pp, (26, 30, 48), (20, 22, 34), (200, 160, 130), st.player.angle,
                st.player.phase, st.player.moving, ring=(70, 150, 255), kind="thief")


# ----- exploration fog -----


fogmap = pygame.Surface((WORLD_W//FOG_S + 2, WORLD_H//FOG_S + 2), pygame.SRCALPHA)
fogmap.fill((0, 0, 0, 255))


def vision_radius():
    return VIS_R * (0.8 if st.player.sneaking else 1.0)


def can_see_pos(pos):
    return dist(pos, st.player.pos) < vision_radius() + 20 and has_line_of_sight(st.player.pos, pos, walls)


def visibility_polygon(origin, radius, rays=72):
    """The area the player can see from `origin`: rays are cast in a circle and stop at walls."""
    near = [w for w in walls if w.inflate(2 * radius, 2 * radius).collidepoint(origin.x, origin.y)]
    pts = []
    for k in range(rays):
        ang = math.tau * k / rays
        ux, uy = math.cos(ang), math.sin(ang)
        best = radius
        end = (origin.x + ux * radius, origin.y + uy * radius)
        for w in near:
            hit = w.clipline((origin.x, origin.y), end)
            if hit:
                best = min(best, math.hypot(hit[0][0] - origin.x, hit[0][1] - origin.y))
        best = min(radius, best + 4)          # a few pixels past the wall so its face is lit
        pts.append((origin.x + ux * best, origin.y + uy * best))
    return pts


def update_fog(poly):
    """Remember (dimly) everything the player has seen: fill the visible area on the fog map."""
    pygame.draw.polygon(fogmap, (0, 0, 0, 135), [(x / FOG_S, y / FOG_S) for x, y in poly])


def draw_fog(surf):
    R = vision_radius()
    poly = visibility_polygon(st.player.pos, R + 40)
    update_fog(poly)
    ix, iy = int(camera.x//FOG_S), int(camera.y//FOG_S)
    cw, ch = W//FOG_S + 3, H//FOG_S + 3
    crop = pygame.Surface((cw, ch), pygame.SRCALPHA)
    crop.blit(fogmap, (0, 0), (ix, iy, cw, ch))
    big = pygame.transform.smoothscale(crop, (cw*FOG_S, ch*FOG_S))
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    ov.blit(big, (-(camera.x - ix*FOG_S), -(camera.y - iy*FOG_S)))
    c = (int(st.player.pos.x-camera.x), int(st.player.pos.y-camera.y))
    # live light: opaque-to-clear gradient around the player (explored memory stays dim),
    # but only inside the area the player can really see, so light does not leak through walls.
    # Everything below works on the small square around the player, not the whole screen.
    rad = int(R) + 41
    box = pygame.Rect(c[0] - rad, c[1] - rad, 2 * rad, 2 * rad).clip(pygame.Rect(0, 0, W, H))
    if box.w > 0 and box.h > 0:
        ox, oy = box.topleft
        lit = ov.subsurface(box).copy()
        steps = 14
        for i in range(steps, -1, -1):
            rr = int(R * (0.55 + 0.45*i/steps) + 40)
            a = int(135 * (i/steps) ** 1.6)
            if a < 135:
                pygame.draw.circle(lit, (0, 0, 0, a), (c[0] - ox, c[1] - oy), rr)
        local = [(x - camera.x - ox, y - camera.y - oy) for x, y in poly]
        mask = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), local)
        lit.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        pygame.draw.polygon(ov, (0, 0, 0, 0), [(x + ox, y + oy) for x, y in local])
        ov.blit(lit, (ox, oy))
    surf.blit(ov, (0, 0))
    surf.blit(get_vignette(), (0, 0))


# ----- minimap -----


_mm_cache = {}


def draw_minimap(surf):
    mw, mh = 280, 192
    x, y = W-mw-18, 58
    sx, sy = mw/WORLD_W, mh/WORLD_H
    if "base" not in _mm_cache:
        base = pygame.Surface((mw, mh), pygame.SRCALPHA)
        base.fill((12, 12, 15, 255))
        for wall in walls:
            r = pygame.Rect(int(wall.x*sx), int(wall.y*sy), max(2, int(wall.w*sx)), max(2, int(wall.h*sy)))
            pygame.draw.rect(base, (120, 118, 114), r)
            pygame.draw.rect(base, (176, 172, 164), (r.x, r.y, r.w, 1))
        _mm_cache["base"] = base
    panel(surf, pygame.Rect(x-6, y-6, mw+12, mh+12), radius=8)
    pygame.draw.rect(surf, (214, 160, 60), pygame.Rect(x-3, y-3, mw+6, mh+6), 1, border_radius=5)
    mp = _mm_cache["base"].copy()
    ov = pygame.Surface((mw, mh), pygame.SRCALPHA)
    for cx, cy, ang in st.security_cams:
        a = cam_angle(cx, cy, ang)
        px, py = cx*sx, cy*sy
        pts = [(px, py)] + [(px+math.cos(a-CAM_HALF+2*CAM_HALF*k/8)*CAM_RANGE*sx, py+math.sin(a-CAM_HALF+2*CAM_HALF*k/8)*CAM_RANGE*sy) for k in range(9)]
        pygame.draw.polygon(ov, (255, 70, 70, 70), pts)
    for g in st.active_guards:
        gx, gy = g.pos.x*sx, g.pos.y*sy
        pygame.draw.polygon(ov, (255, 60, 60, 80), [(gx, gy), (gx+math.cos(g.angle-.4)*22, gy+math.sin(g.angle-.4)*22), (gx+math.cos(g.angle+.4)*22, gy+math.sin(g.angle+.4)*22)])
    mp.blit(ov, (0, 0))
    for cx, cy, ang in st.security_cams:
        px, py = int(cx*sx), int(cy*sy)
        pygame.draw.rect(mp, (30, 30, 34), (px-4, py-3, 8, 6))
        pygame.draw.rect(mp, (255, 90, 90), (px-4, py-3, 8, 6), 1)
        pygame.draw.circle(mp, (255, 60, 60), (px, py), 2)
    for a in artifacts:
        if not a["taken"]:
            diamond(mp, (a["pos"].x*sx, a["pos"].y*sy), 5, (255, 200, 40))
    draw_minimap_extras(mp, sx, sy)
    ex, ey = int(EXIT_POS.x*sx), int(EXIT_POS.y*sy)
    er = pygame.Rect(ex-9, max(0, ey-9), 18, 18)
    pygame.draw.rect(mp, (30, 170, 70), er, border_radius=3)
    pygame.draw.rect(mp, (230, 255, 235), er, 1, border_radius=3)
    pygame.draw.circle(mp, (255, 255, 255), (er.x+11, er.y+4), 2)
    pygame.draw.line(mp, (255, 255, 255), (er.x+10, er.y+6), (er.x+8, er.y+11), 2)
    pygame.draw.line(mp, (255, 255, 255), (er.x+8, er.y+11), (er.x+4, er.y+14), 2)
    pygame.draw.line(mp, (255, 255, 255), (er.x+10, er.y+7), (er.x+14, er.y+9), 2)
    pygame.draw.line(mp, (255, 255, 255), (er.x+8, er.y+11), (er.x+11, er.y+15), 2)
    for g in st.active_guards:
        gp = (int(g.pos.x*sx), int(g.pos.y*sy))
        pygame.draw.circle(mp, (255, 255, 255), gp, 5)
        pygame.draw.circle(mp, (235, 30, 30), gp, 4)
    pp = (int(st.player.pos.x*sx), int(st.player.pos.y*sy))
    pygame.draw.circle(mp, (90, 140, 255), pp, 8, 1)
    pygame.draw.circle(mp, (255, 255, 255), pp, 6)
    pygame.draw.circle(mp, (30, 80, 235), pp, 5)
    surf.blit(mp, (x, y))


def draw_minimap_extras(mp, sx, sy):
    for a in artifacts:
        if a.get("rare") and not a["taken"]:
            diamond(mp, (a["pos"].x * sx, a["pos"].y * sy), 7, (190, 90, 255))
            diamond(mp, (a["pos"].x * sx, a["pos"].y * sy), 4, (255, 255, 255))
    for l in st.lures:
        pygame.draw.circle(mp, (255, 230, 120), (int(l["pos"].x * sx), int(l["pos"].y * sy)), 3, 1)
