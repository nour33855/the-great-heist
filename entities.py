"""The thief (Player) and the police (Guard): movement, vision and the guard state machine."""
import math
import pygame
import random
import state as st
from settings import GOLD_2, RED, WORLD_H, WORLD_W
from core import MED
from utils import angle_diff, clamp, dist, draw_text, has_line_of_sight, lerp, make_overlay, world_to_screen
from sound import sfx
from world import solids, walls
import navigation
from render import draw_person


# ---------- player ----------


# ---------- player ----------
class Player:
    def __init__(self):
        self.pos = pygame.Vector2(490, 1080)   # next to a display case, not inside it
        self.radius = 15
        self.speed = 270
        self.sneak_speed = 130
        self.angle = 0
        self.sneaking = False
        self.carry = 0
        self.score = 0
        self.noise = 0
        self.health = 100
        self.phase = 0.0
        self.moving = False
        self.bonus = 0

    def move(self, dx, dy, dt):
        v = pygame.Vector2(dx,dy)
        if v.length_squared():
            v = v.normalize()
            self.angle = math.atan2(v.y, v.x)
        speed = self.sneak_speed if self.sneaking else self.speed
        if st.boots_t > 0: speed *= 1.45
        move = v * speed * dt
        self.moving = v.length_squared() > 0
        if self.moving: self.phase += speed*dt/9
        self._move_axis(move.x, 0)
        self._move_axis(0, move.y)

    def _move_axis(self, dx, dy):
        new = self.pos + pygame.Vector2(dx,dy)
        r = self.radius
        test = pygame.Rect(new.x-r, new.y-r, r*2, r*2)
        for wall in solids:
            if test.colliderect(wall):
                return
        self.pos = new
        self.pos.x = clamp(self.pos.x, r+40, WORLD_W-r-40)
        self.pos.y = clamp(self.pos.y, r+40, WORLD_H-r-40)

    def update(self, dt, keys):
        dx = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        self.sneaking = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        self.move(dx, dy, dt)
        target_noise = 0 if self.sneaking else min(1, math.hypot(dx,dy))
        self.noise = lerp(self.noise, target_noise, dt * 8)


st.player = Player()


# ---------- guards ----------


# ---------- guards ----------
class Guard:
    def __init__(self, pos, patrol_points, name):
        self.pos = pygame.Vector2(pos)
        self.home = self.pos.copy()
        self.patrol = [pygame.Vector2(p) for p in patrol_points]
        self.i = 0
        self.name = name
        self.speed = 115
        self.angle = 0
        self.state = "patrol"
        self.alert = 0.0
        self.search_timer = 0.0
        self.last_seen = self.pos.copy()
        self.vision_range = 520
        self.fov = math.radians(68)
        self.body_radius = 16
        self.phase = 0.0
        self.moving = False
        self.path = None                    # waypoints around obstacles (see navigation.py)
        self.path_goal = pygame.Vector2()
        self.repath_t = random.uniform(0, .3)

    spd = 1.0
    inv_t = 0.0
    search_pts = None

    def can_see(self):
        d = dist(self.pos, st.player.pos)
        if d > self.vision_range * (0.7 if st.player.sneaking else 1.0):
            return False
        a = math.atan2(st.player.pos.y-self.pos.y, st.player.pos.x-self.pos.x)
        if abs(angle_diff(a, self.angle)) > self.fov/2:
            return False
        if not has_line_of_sight(self.pos, st.player.pos, walls):
            return False
        return True

    def lure(self, pos):
        self.state = "investigate"
        self.last_seen = pygame.Vector2(pos)
        self.alert = max(self.alert, .4)
        self.inv_t = 0.0

    def _start_search(self):
        self.state = "search"
        self.search_timer = 0.0
        pts = []
        for _ in range(14):
            ang = random.uniform(0, math.tau); r = random.uniform(90, 230)
            q = self.pos + pygame.Vector2(math.cos(ang), math.sin(ang)) * r
            if not any(pygame.Rect(q.x-16, q.y-16, 32, 32).colliderect(w) for w in solids):
                pts.append(q)
            if len(pts) >= 2: break
        self.search_pts = pts

    def update(self, dt):

        visible = self.can_see()
        heard = False
        if not visible and st.player.noise > .6:
            hr = st.HEAR_R if has_line_of_sight(self.pos, st.player.pos, walls) else st.HEAR_R * .5
            heard = dist(self.pos, st.player.pos) < hr
        k = st.DIFF["detect"]
        if visible:
            self.alert = min(1, self.alert + dt * (.35 if st.player.sneaking else 1.65) * k * self.react)
            self.last_seen = st.player.pos.copy()
        elif heard:
            self.alert = min(1, self.alert + dt * .55 * k * self.react)
            self.last_seen = st.player.pos.copy()
        else:
            self.alert = max(0, self.alert - dt * .4)
        if self.alert > .5:
            st.spotted = True
        prev = self.state
        if self.alert > .85:
            self.state = "chase"
        elif self.alert > .35 and self.state in ("patrol", "search"):
            self.state = "investigate"; self.inv_t = 0
        elif self.state == "chase" and self.alert < .35:
            self.state = "investigate"; self.inv_t = 0
        if prev != "chase" and self.state == "chase":
            sfx("alarm")

        target = None
        speed = self.speed * self.spd
        self.moving = False
        if self.state == "patrol":
            target = self.patrol[self.i]
            if dist(self.pos, target) < 18:
                self.i = (self.i + 1) % len(self.patrol)
                target = self.patrol[self.i]
        elif self.state == "investigate":
            target = self.last_seen
            speed = 145 * self.spd * self.react
            self.inv_t += dt
            if dist(self.pos, target) < 22 or self.inv_t > 9:
                self._start_search(); target = None
        elif self.state == "search":
            # look around, then check nearby spots
            self.search_timer += dt
            self.angle += math.sin(self.search_timer * 2.4) * dt * 3.0
            if self.search_pts and self.search_timer > 1.3:
                t = self.search_pts[0]
                if dist(self.pos, t) < 20:
                    self.search_pts.pop(0)
                else:
                    target = t; speed = 95 * self.spd
            if self.search_timer > 6.5:
                self.state = "patrol"; self.search_timer = 0
        elif self.state == "chase":
            target = st.player.pos
            speed = 170 * self.spd * self.react

        if target is not None:
            target = self._steer(target, dt)
            d = target - self.pos
            if d.length_squared():
                direction = d.normalize()
                self.angle = math.atan2(direction.y, direction.x)
                step = direction * speed * dt
                self._move(step.x, step.y)
                self.moving = True
                self.phase += step.length()/9

    def _steer(self, target, dt):
        """The point to walk towards: the target itself if the way is clear, otherwise the next
        waypoint of a path around the walls (recomputed a couple of times per second)."""
        t = pygame.Vector2(target)
        if navigation.line_clear(self.pos, t):
            self.path = None
            self.repath_t = 0.0
            return t
        self.repath_t -= dt
        if self.repath_t <= 0 or self.path_goal.distance_to(t) > 60:
            self.path = navigation.find_path(self.pos, t)
            self.path_goal = t
            self.repath_t = .45 + random.random() * .2
        while self.path and self.pos.distance_to(self.path[0]) < 12:
            self.path.pop(0)
        return self.path[0] if self.path else t

    def _move(self, dx, dy):
        # one axis at a time, so a guard slides along a wall instead of sticking to it
        r = self.body_radius
        for ax, ay in ((dx, 0), (0, dy)):
            new = self.pos + pygame.Vector2(ax, ay)
            test = pygame.Rect(new.x-r, new.y-r, r*2, r*2)
            if not any(test.colliderect(w) for w in solids):
                self.pos = new

    def draw(self, surf, cam):
        p = world_to_screen(self.pos, cam)
        a1 = self.angle - self.fov/2
        a2 = self.angle + self.fov/2
        pts = [p]
        for k in range(16):
            a = lerp(a1, a2, k/15)
            pts.append((p.x + math.cos(a)*self.vision_range, p.y + math.sin(a)*self.vision_range))
        ov = make_overlay(pts, pad=3)
        if ov:
            cone, (ox, oy) = ov
            local = [(x - ox, y - oy) for x, y in pts]
            pygame.draw.polygon(cone, (255, 55, 55, 48 if self.state=="patrol" else 80), local)
            pygame.draw.polygon(cone, (255, 90, 90, 110), local, 2)
            surf.blit(cone, (ox, oy))
        draw_person(surf, p, (36, 56, 112), (22, 30, 58), (214, 176, 142), self.angle,
                    self.phase, self.moving, ring=(255, 70, 70), kind="police")
        if self.alert > .05:
            bw = 46
            pygame.draw.rect(surf, (20,20,20), (p.x-bw/2,p.y-50,bw,6), border_radius=3)
            pygame.draw.rect(surf, RED, (p.x-bw/2,p.y-50,bw*self.alert,6), border_radius=3)
        if self.state in ("chase", "investigate", "search"):
            draw_text(surf, "!" if self.state == "chase" else "?", (p.x, p.y-68), MED, RED if self.state == "chase" else GOLD_2, "center")


guards = []


guard_specs = [
    ((420, 720), [(420,720),(720,720),(720,1160),(420,1160)], "G1"),
    ((1500, 180), [(1180,180),(1935,180),(1935,500),(1180,500)], "G2"),
    ((2550, 720), [(2450,720),(3000,720),(3000,1160),(2450,1160)], "G3"),
    ((1450, 1450), [(1150,1450),(1950,1450),(1950,1950),(1150,1950)], "G4"),
    ((600, 1500), [(200,1500),(850,1485),(850,1950),(200,1950)], "G5"),
]


for pos, patrol, name in guard_specs:
    guards.append(Guard(pos, patrol, name))


st.active_guards = list(guards)   # only the guards on duty for the current difficulty
