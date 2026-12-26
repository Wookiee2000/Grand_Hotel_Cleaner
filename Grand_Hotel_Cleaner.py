import pygame
import random
import math
import sys
import array
import os
from collections import deque

# --- CONFIGURATION ---
TILE_SIZE = 40
GRID_W = 20
GRID_H = 13
FPS = 60
SCREEN_W = GRID_W * TILE_SIZE      # 800
PLAY_H = GRID_H * TILE_SIZE        # 520
HUD_HEIGHT = 80
SCREEN_H = PLAY_H + HUD_HEIGHT     # 600

# Palette (Classic Vintage Hotel Arcade)
BG_COLOR = (28, 22, 30)
WALL_DARK = (58, 36, 38)
WALL_TOP = (92, 54, 52)
WALL_TRIM = (176, 132, 74)
FLOOR_A = (64, 42, 46)
FLOOR_B = (54, 35, 39)
CARPET_A = (108, 38, 44)
CARPET_B = (96, 32, 38)

GOLD = (240, 198, 84)
WHITE = (245, 240, 232)
CYAN = (96, 220, 245)
GREEN = (100, 220, 120)
RED = (230, 80, 80)
GHOST_COLOR = (190, 235, 255)
MESS_COLOR = (128, 108, 72)
SLOB_COLOR = (195, 132, 92)
SPAWNER_GHOST = (130, 80, 175)
SPAWNER_GUEST = (145, 110, 60)


def resource_path(relative_path):
    """Returns the correct path whether running as a .py script or PyInstaller exe."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


# --- PROCEDURAL RETRO SOUND SYNTHESIZER ---
class SoundBank:
    """Generates chiptune/arcade Sound objects purely in memory (no external files)."""
    SAMPLE_RATE = 22050

    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
            self._build_all()
        except pygame.error:
            self.enabled = False

    def _make_sound(self, samples):
        buf = array.array("h", samples)
        return pygame.mixer.Sound(buffer=buf)

    def _sweep(self, duration, f_start, f_end, wave="square", volume=0.25, decay=1.0):
        n = int(self.SAMPLE_RATE * duration)
        out = []
        phase = 0.0
        for i in range(n):
            t = i / n
            freq = f_start + (f_end - f_start) * t
            phase += math.tau * freq / self.SAMPLE_RATE
            if wave == "square":
                s = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "sine":
                s = math.sin(phase)
            elif wave == "triangle":
                s = (2.0 / math.pi) * math.asin(math.sin(phase))
            elif wave == "noise":
                s = random.uniform(-1.0, 1.0)
            else:
                s = math.sin(phase)
            env = (1.0 - t) ** decay
            val = int(max(-1.0, min(1.0, s * env * volume)) * 32767)
            out.append(val)
        return self._make_sound(out)

    def _arpeggio(self, notes, note_dur=0.06, wave="square", volume=0.22):
        out = []
        for freq in notes:
            n = int(self.SAMPLE_RATE * note_dur)
            phase = 0.0
            for i in range(n):
                t = i / n
                phase += math.tau * freq / self.SAMPLE_RATE
                if wave == "square":
                    s = 1.0 if math.sin(phase) >= 0 else -1.0
                elif wave == "triangle":
                    s = (2.0 / math.pi) * math.asin(math.sin(phase))
                else:
                    s = math.sin(phase)
                env = (1.0 - t) ** 0.7
                out.append(int(max(-1.0, min(1.0, s * env * volume)) * 32767))
        return self._make_sound(out)

    def _hotel_ding(self, duration=0.55, base_freq=1046.5, volume=0.28):
        n = int(self.SAMPLE_RATE * duration)
        out = []
        for i in range(n):
            t = i / self.SAMPLE_RATE
            prog = i / n
            env = math.exp(-t * 6.5) * (1.0 - prog ** 4)
            s = (
                0.70 * math.sin(math.tau * base_freq * t)
                + 0.25 * math.sin(math.tau * base_freq * 2.0 * t)
                + 0.10 * math.sin(math.tau * base_freq * 3.01 * t)
            )
            out.append(int(max(-1.0, min(1.0, s * env * volume)) * 32767))
        return self._make_sound(out)

    def _mega_flush(self, duration=0.75, volume=0.32):
        n = int(self.SAMPLE_RATE * duration)
        out = []
        phase = 0.0
        lp = 0.0
        for i in range(n):
            t = i / n
            freq = 220 * (1.0 - t * 0.78)
            phase += math.tau * freq / self.SAMPLE_RATE
            bass = math.sin(phase) * 0.45
            raw_noise = random.uniform(-1.0, 1.0)
            cutoff = 0.08 + 0.35 * (1.0 - t)
            lp += (raw_noise - lp) * cutoff
            env = math.sin(t * math.pi) ** 0.6
            s = (bass + lp * 1.3) * env * volume
            out.append(int(max(-1.0, min(1.0, s)) * 32767))
        return self._make_sound(out)

    def _build_all(self):
        self.sounds["shoot"] = self._sweep(0.08, 920, 260, wave="square", volume=0.14, decay=1.3)
        self.sounds["clean"] = self._sweep(0.09, 420, 980, wave="sine", volume=0.20, decay=0.9)
        self.sounds["hit"] = self._sweep(0.06, 260, 120, wave="square", volume=0.16, decay=1.4)
        self.sounds["enemy_down"] = self._sweep(0.18, 380, 90, wave="noise", volume=0.24, decay=1.1)
        self.sounds["spawner_down"] = self._sweep(0.32, 240, 45, wave="noise", volume=0.30, decay=0.9)
        self.sounds["pickup"] = self._arpeggio([587.3, 880.0], note_dur=0.065, wave="square", volume=0.18)
        self.sounds["key"] = self._arpeggio([523.3, 659.3, 1046.5], note_dur=0.06, wave="triangle", volume=0.26)
        self.sounds["door"] = self._arpeggio([330.0, 440.0, 660.0], note_dur=0.05, wave="square", volume=0.18)
        self.sounds["flush"] = self._mega_flush()
        self.sounds["hurt"] = self._sweep(0.11, 160, 75, wave="square", volume=0.18, decay=1.2)
        self.sounds["elevator"] = self._hotel_ding()
        self.sounds["gameover"] = self._arpeggio([392.0, 349.2, 311.1, 261.6], note_dur=0.14, wave="triangle", volume=0.26)

    def play(self, name):
        if not self.enabled or self.muted:
            return
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted


# --- MIDI MUSIC MANAGER ---
class MusicManager:
    """Streams MIDI soundtrack files via pygame.mixer.music."""
    TRACKS = {
        "title": "music/01_title_screen.mid",
        "stage1": "music/02_stage1_loop.mid",
        "stage2": "music/03_stage2_loop.mid",
        "boss": "music/04_boss_battle.mid",
        "stage_clear": "music/05_stage_clear.mid",
        "game_over": "music/06_game_over.mid",
        "coin": "music/07_coin_pickup.mid",
        "death": "music/08_player_death.mid",
        "victory": "music/09_ending_victory.mid",
    }

    def __init__(self, volume=0.45):
        self.enabled = bool(pygame.mixer.get_init())
        self.muted = False
        self.volume = volume
        self.current_track = None
        if self.enabled:
            pygame.mixer.music.set_volume(self.volume)

    def play(self, key, loop=True, restart=False):
        if not self.enabled or self.muted:
            return
        if not restart and self.current_track == key:
            return
        rel_path = self.TRACKS.get(key)
        if not rel_path:
            return
        full_path = resource_path(rel_path)
        if not os.path.exists(full_path):
            return
        try:
            pygame.mixer.music.load(full_path)
            pygame.mixer.music.play(-1 if loop else 0)
            self.current_track = key
        except pygame.error:
            # Skip gracefully if the system's SDL build lacks MIDI playback
            pass

    def stop(self):
        if self.enabled:
            pygame.mixer.music.stop()
            self.current_track = None

    def set_muted(self, muted):
        self.muted = muted
        if not self.enabled:
            return
        if muted:
            pygame.mixer.music.set_volume(0.0)
        else:
            pygame.mixer.music.set_volume(self.volume)


# --- PROCEDURAL FLOOR GENERATOR ---
def _bfs_distances(grid, start, passable):
    """Returns dict of (c, r) -> distance from start using passable tile chars."""
    q = deque([start])
    dist = {start: 0}
    while q:
        c, r = q.popleft()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nc, nr = c + dc, r + dr
            if 0 <= nc < GRID_W and 0 <= nr < GRID_H and (nc, nr) not in dist:
                if grid[nr][nc] in passable:
                    dist[(nc, nr)] = dist[(c, r)] + 1
                    q.append((nc, nr))
    return dist


def generate_hotel_floor(floor_num):
    """Generates a guaranteed-solvable 20x13 hotel floor that scales with floor_num."""
    grid = [
        ["#" if (r == 0 or r == GRID_H - 1 or c == 0 or c == GRID_W - 1) else "."
         for c in range(GRID_W)]
        for r in range(GRID_H)
    ]

    layout_style = random.choice(["corridor", "suites", "atrium"])
    door_candidates = []

    if layout_style == "corridor":
        corridor_r = random.choice([5, 6, 7])
        wall_top = corridor_r - 1
        wall_bot = corridor_r + 1

        for c in range(1, GRID_W - 1):
            grid[wall_top][c] = "#"
            grid[wall_bot][c] = "#"

        dividers = sorted(random.sample(range(4, GRID_W - 4), 2))
        if dividers[1] - dividers[0] < 4:
            dividers = [6, 13]
        for dc in dividers:
            for r in range(1, wall_top):
                grid[r][dc] = "#"
            for r in range(wall_bot + 1, GRID_H - 1):
                grid[r][dc] = "#"

        segments = [(1, dividers[0] - 1), (dividers[0] + 1, dividers[1] - 1), (dividers[1] + 1, GRID_W - 2)]
        for a, b in segments:
            door_c = random.randint(a, b)
            grid[wall_top][door_c] = "."
            door_candidates.append((door_c, wall_top))

            door_c2 = random.randint(a, b)
            grid[wall_bot][door_c2] = "."
            door_candidates.append((door_c2, wall_bot))

    elif layout_style == "suites":
        v_walls = [random.randint(6, 7), random.randint(12, 13)]
        h_wall = random.choice([5, 6, 7])

        for r in range(1, GRID_H - 1):
            for vc in v_walls:
                grid[r][vc] = "#"
        for c in range(1, GRID_W - 1):
            grid[h_wall][c] = "#"

        for vc in v_walls:
            r1 = random.randint(1, h_wall - 1)
            r2 = random.randint(h_wall + 1, GRID_H - 2)
            grid[r1][vc] = "."
            grid[r2][vc] = "."
            door_candidates.extend([(vc, r1), (vc, r2)])

        c_segments = [(1, v_walls[0] - 1), (v_walls[0] + 1, v_walls[1] - 1), (v_walls[1] + 1, GRID_W - 2)]
        for a, b in c_segments:
            dc = random.randint(a, b)
            grid[h_wall][dc] = "."
            door_candidates.append((dc, h_wall))

    else:  # "atrium"
        for r in range(4, 9):
            for c in range(7, 13):
                if r in (4, 8) or c in (7, 12):
                    grid[r][c] = "#"
        openings = [(9, 4), (10, 8), (7, 6), (12, 6)]
        for oc, or_ in openings:
            grid[or_][oc] = "."
            door_candidates.append((oc, or_))
        for pc, pr in ((3, 3), (3, 9), (16, 3), (16, 9)):
            if random.random() < 0.75:
                grid[pr][pc] = "#"

    open_tiles = [
        (c, r) for r in range(1, GRID_H - 1) for c in range(1, GRID_W - 1)
        if grid[r][c] == "." and (c, r) not in door_candidates
    ]
    left_tiles = [(c, r) for (c, r) in open_tiles if c <= 5]
    start = random.choice(left_tiles if left_tiles else open_tiles)
    grid[start[1]][start[0]] = "P"

    dists = _bfs_distances(grid, start, passable={".", "P"})
    far_tiles = sorted(
        [(d, pos) for pos, d in dists.items() if pos != start and pos not in door_candidates],
        reverse=True
    )
    top_slice = far_tiles[:max(1, len(far_tiles) // 6)]
    exit_tile = random.choice(top_slice)[1]
    grid[exit_tile[1]][exit_tile[0]] = "E"

    random.shuffle(door_candidates)
    placed_doors = []
    max_doors = min(3, 1 + floor_num // 2)
    for dc, dr in door_candidates:
        if len(placed_doors) >= max_doors:
            break
        if (dc, dr) in (start, exit_tile):
            continue
        horiz_choke = grid[dr][dc - 1] == "#" and grid[dr][dc + 1] == "#"
        vert_choke = grid[dr - 1][dc] == "#" and grid[dr + 1][dc] == "#"
        if horiz_choke or vert_choke:
            grid[dr][dc] = "D"
            placed_doors.append((dc, dr))

    reachable_no_keys = _bfs_distances(grid, start, passable={".", "P"})
    key_spots = [
        pos for pos in reachable_no_keys
        if grid[pos[1]][pos[0]] == "." and pos not in door_candidates
    ]
    keys_needed = max(1, len(placed_doors))
    if len(key_spots) < keys_needed:
        for dc, dr in placed_doors:
            grid[dr][dc] = "."
        placed_doors.clear()
        reachable_no_keys = _bfs_distances(grid, start, passable={".", "P"})
        key_spots = [pos for pos in reachable_no_keys if grid[pos[1]][pos[0]] == "."]

    def pop_random(pool, count, min_dist_from_start=0):
        chosen = []
        candidates = [pos for pos in pool if dists.get(pos, 0) >= min_dist_from_start]
        random.shuffle(candidates)
        for pos in candidates:
            if len(chosen) >= count:
                break
            if grid[pos[1]][pos[0]] == ".":
                chosen.append(pos)
                pool.remove(pos)
        return chosen

    for kc, kr in pop_random(key_spots, len(placed_doors), min_dist_from_start=1):
        grid[kr][kc] = "K"

    free_tiles = [
        pos for pos in dists
        if grid[pos[1]][pos[0]] == "." and pos not in door_candidates
    ]

    n_ghost_spawners = min(4, 1 + floor_num // 2)
    n_guest_spawners = min(4, 1 + (floor_num - 1) // 2)
    n_ghosts = min(8, 2 + floor_num)
    n_guests = min(7, 2 + floor_num // 2)
    n_messes = min(22, 8 + floor_num * 2)
    n_coffee = min(5, 2 + floor_num // 3)
    n_bombs = 1 if floor_num % 2 == 1 else 2
    n_tips = min(8, 3 + floor_num // 2)

    for sc, sr in pop_random(free_tiles, n_ghost_spawners, min_dist_from_start=5):
        grid[sr][sc] = "G"
    for sc, sr in pop_random(free_tiles, n_guest_spawners, min_dist_from_start=5):
        grid[sr][sc] = "S"
    for ec, er in pop_random(free_tiles, n_ghosts, min_dist_from_start=4):
        grid[er][ec] = "g"
    for ec, er in pop_random(free_tiles, n_guests, min_dist_from_start=4):
        grid[er][ec] = "s"

    for cc, cr in pop_random(free_tiles, n_coffee, min_dist_from_start=1):
        grid[cr][cc] = "C"
    for bc, br in pop_random(free_tiles, n_bombs, min_dist_from_start=2):
        grid[br][bc] = "B"
    for tc, tr in pop_random(free_tiles, n_tips, min_dist_from_start=2):
        grid[tr][tc] = "T"
    for mc, mr in pop_random(free_tiles, n_messes, min_dist_from_start=1):
        grid[mr][mc] = "M"

    return ["".join(row) for row in grid]


# --- ENTITIES ---
class Entity:
    def __init__(self, x, y, radius=13):
        self.x = x
        self.y = y
        self.radius = radius


class Player(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, radius=12)
        self.speed = 170
        self.dir = (1, 0)
        self.health = 100.0
        self.max_health = 100.0
        self.score = 0
        self.keys = 0
        self.bombs = 1
        self.shoot_cooldown = 0.0
        self.hurt_flash = 0.0
        self.hurt_sfx_cd = 0.0


class Projectile:
    def __init__(self, x, y, dx, dy):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.speed = 420
        self.radius = 6
        self.life = 1.2


class Enemy(Entity):
    def __init__(self, x, y, kind, floor_num=1):
        super().__init__(x, y, radius=13)
        self.kind = kind
        speed_boost = min(45, (floor_num - 1) * 4)
        self.hp = 1 if kind == "ghost" else (2 if floor_num < 5 else 3)
        self.speed = (68 if kind == "ghost" else 52) + speed_boost
        self.mess_timer = random.uniform(2.5, 5.0)
        self.hit_flash = 0.0
        self.bob_offset = random.uniform(0, math.tau)


class Spawner(Entity):
    def __init__(self, x, y, kind, floor_num=1):
        super().__init__(x, y, radius=16)
        self.kind = kind
        self.hp = 4 + min(4, floor_num // 3)
        self.timer = random.uniform(2.5, 5.0)
        self.hit_flash = 0.0


# --- MAIN GAME ---
class Game:
    def __init__(self):
        try:
            pygame.mixer.pre_init(frequency=SoundBank.SAMPLE_RATE, size=-16, channels=1, buffer=512)
        except pygame.error:
            pass
        pygame.init()
        self.sfx = SoundBank()
        self.music = MusicManager(volume=0.45)
        self.music.play("title", loop=True)

        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Grand Hotel Cleaner (Endless Edition)")
        self.clock = pygame.time.Clock()
        self.font_sm = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_md = pygame.font.SysFont("consolas", 22, bold=True)
        self.font_lg = pygame.font.SysFont("consolas", 40, bold=True)

        # Pre-allocated reusable surfaces
        self.static_bg = pygame.Surface((SCREEN_W, PLAY_H))
        self.overlay_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.overlay_surf.fill((12, 8, 16, 200))
        self.flash_surf = pygame.Surface((SCREEN_W, PLAY_H), pygame.SRCALPHA)

        self.state = "TITLE"  # TITLE, PLAYING, GAME_OVER
        self.floor_num = 1
        self.best_floor = 1
        self.high_score = 0
        self.status_msg = ""
        self.status_timer = 0.0
        self.screen_flash = 0.0
        self.total_time = 0.0

        self.walls = set()
        self.doors = set()
        self.exit_pos = None
        self.messes = []
        self.pickups = []
        self.enemies = []
        self.spawners = []
        self.projectiles = []
        self.particles = []

        self.player = Player(100, 100)
        self.load_floor(1, reset_stats=True)

    def play_floor_music(self, floor_num):
        if floor_num % 5 == 0:
            self.music.play("boss", loop=True)
        elif floor_num % 2 == 1:
            self.music.play("stage1", loop=True)
        else:
            self.music.play("stage2", loop=True)

    def notify(self, msg, duration=2.4):
        self.status_msg = msg
        self.status_timer = duration

    def _bake_static_bg(self):
        """Renders static floor tiles and walls once per floor for fast blitting."""
        surf = self.static_bg
        for r in range(GRID_H):
            for c in range(GRID_W):
                rect = (c * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if (r + c) % 2 == 0:
                    color = CARPET_A if 2 <= c <= 17 and 2 <= r <= 10 else FLOOR_A
                else:
                    color = CARPET_B if 2 <= c <= 17 and 2 <= r <= 10 else FLOOR_B
                pygame.draw.rect(surf, color, rect)

        for (c, r) in self.walls:
            x, y = c * TILE_SIZE, r * TILE_SIZE
            pygame.draw.rect(surf, WALL_DARK, (x, y, TILE_SIZE, TILE_SIZE))
            pygame.draw.rect(surf, WALL_TOP, (x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 10))
            pygame.draw.rect(surf, WALL_TRIM, (x + 2, y + TILE_SIZE - 10, TILE_SIZE - 4, 2))

    def load_floor(self, floor_num, reset_stats=False, heal_bonus=0):
        self.floor_num = floor_num
        self.best_floor = max(self.best_floor, floor_num)

        self.walls.clear()
        self.doors.clear()
        self.messes.clear()
        self.pickups.clear()
        self.enemies.clear()
        self.spawners.clear()
        self.projectiles.clear()
        self.particles.clear()
        self.exit_pos = None

        if reset_stats:
            old_score = 0
            old_health = 100.0
            old_keys = 0
            old_bombs = 1
        else:
            old_score = self.player.score
            old_health = min(100.0, self.player.health + heal_bonus)
            old_keys = self.player.keys
            old_bombs = self.player.bombs

        grid = generate_hotel_floor(floor_num)
        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                cx = c * TILE_SIZE + TILE_SIZE // 2
                cy = r * TILE_SIZE + TILE_SIZE // 2
                if ch == "#":
                    self.walls.add((c, r))
                elif ch == "D":
                    self.doors.add((c, r))
                elif ch == "E":
                    self.exit_pos = (cx, cy)
                elif ch == "P":
                    self.player = Player(cx, cy)
                elif ch == "M":
                    self.messes.append([cx, cy, random.randint(0, 2)])
                elif ch in ("K", "C", "B", "T"):
                    self.pickups.append([cx, cy, ch])
                elif ch == "G":
                    self.spawners.append(Spawner(cx, cy, "ghost", floor_num))
                elif ch == "S":
                    self.spawners.append(Spawner(cx, cy, "guest", floor_num))
                elif ch == "g":
                    self.enemies.append(Enemy(cx, cy, "ghost", floor_num))
                elif ch == "s":
                    self.enemies.append(Enemy(cx, cy, "guest", floor_num))

        self.player.score = old_score
        self.player.health = old_health
        self.player.keys = old_keys
        self.player.bombs = old_bombs
        self._bake_static_bg()
        self.notify(f"FLOOR {floor_num}: TIDY UP & REACH THE ELEVATOR!")

    def spawn_particles(self, x, y, color, count=10, speed=110):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.particles.append([
                x, y, math.cos(ang) * spd, math.sin(ang) * spd,
                random.uniform(0.25, 0.55), color, random.randint(2, 5)
            ])

    def is_blocked(self, x, y, radius, can_open_door=False):
        left = int((x - radius) // TILE_SIZE)
        right = int((x + radius) // TILE_SIZE)
        top = int((y - radius) // TILE_SIZE)
        bottom = int((y + radius) // TILE_SIZE)
        for r in range(top, bottom + 1):
            for c in range(left, right + 1):
                if (c, r) in self.walls:
                    return True
                if (c, r) in self.doors:
                    if can_open_door and self.player.keys > 0:
                        self.doors.remove((c, r))
                        self.player.keys -= 1
                        self.sfx.play("door")
                        self.spawn_particles(
                            c * TILE_SIZE + TILE_SIZE // 2,
                            r * TILE_SIZE + TILE_SIZE // 2,
                            GOLD, 14, 140
                        )
                        self.notify("SUITE DOOR UNLOCKED!")
                        continue  # Keep checking other overlapping tiles
                    return True
        return False

    def move_entity(self, ent, dx, dy, can_open_door=False):
        nx = ent.x + dx
        if not self.is_blocked(nx, ent.y, ent.radius, can_open_door):
            ent.x = nx
        ny = ent.y + dy
        if not self.is_blocked(ent.x, ny, ent.radius, can_open_door):
            ent.y = ny

    def trigger_bomb(self):
        if self.player.bombs <= 0:
            self.notify("NO MEGA-FLUSH LEFT!")
            return
        self.player.bombs -= 1
        self.screen_flash = 0.35
        self.sfx.play("flush")
        radius = 240
        cleared = 0
        for e in self.enemies[:]:
            if math.hypot(e.x - self.player.x, e.y - self.player.y) <= radius:
                self.enemies.remove(e)
                self.spawn_particles(e.x, e.y, CYAN, 12, 160)
                self.player.score += 100
                cleared += 1
        for m in self.messes[:]:
            if math.hypot(m[0] - self.player.x, m[1] - self.player.y) <= radius:
                self.messes.remove(m)
                self.spawn_particles(m[0], m[1], WHITE, 8, 90)
                self.player.score += 50
                cleared += 1
        for sp in self.spawners[:]:
            if math.hypot(sp.x - self.player.x, sp.y - self.player.y) <= radius:
                sp.hp -= 2
                sp.hit_flash = 0.2
                if sp.hp <= 0:
                    self.spawners.remove(sp)
                    self.spawn_particles(sp.x, sp.y, GOLD, 16, 150)
                    self.player.score += 250
        self.notify(f"MEGA-FLUSH! CLEARED {cleared} HAZARDS!")

    def update(self, dt):
        self.total_time += dt
        if self.status_timer > 0:
            self.status_timer -= dt
        if self.screen_flash > 0:
            self.screen_flash = max(0, self.screen_flash - dt)

        for p in self.particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] <= 0:
                self.particles.remove(p)

        if self.state != "PLAYING":
            return

        p = self.player
        p.shoot_cooldown = max(0.0, p.shoot_cooldown - dt)
        p.hurt_flash = max(0.0, p.hurt_flash - dt)
        p.hurt_sfx_cd = max(0.0, p.hurt_sfx_cd - dt)

        # Classic Gauntlet slow energy drain
        p.health -= 1.15 * dt
        if p.health <= 0:
            p.health = 0
            self.high_score = max(self.high_score, p.score)
            self.sfx.play("gameover")
            self.music.play("death", loop=False, restart=True)
            # Optional: use "game_over" instead if you prefer a looping game-over theme
            self.state = "GAME_OVER"
            return
        if p.health < 25 and self.status_timer <= 0:
            self.notify("CLEANER NEEDS COFFEE BADLY!", 1.5)

        # Player movement
        keys = pygame.key.get_pressed()
        mx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        my = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        if mx != 0 or my != 0:
            length = math.hypot(mx, my)
            mx /= length
            my /= length
            p.dir = (mx, my)
            self.move_entity(p, mx * p.speed * dt, my * p.speed * dt, can_open_door=True)

        # Shooting Soap Blaster
        if keys[pygame.K_SPACE] and p.shoot_cooldown <= 0:
            dx, dy = p.dir
            self.projectiles.append(Projectile(p.x + dx * 14, p.y + dy * 14, dx, dy))
            p.shoot_cooldown = 0.2
            self.sfx.play("shoot")

        # Update projectiles
        for proj in self.projectiles[:]:
            proj.x += proj.dx * proj.speed * dt
            proj.y += proj.dy * proj.speed * dt
            proj.life -= dt

            if proj.life <= 0 or self.is_blocked(proj.x, proj.y, proj.radius):
                self.spawn_particles(proj.x, proj.y, CYAN, 5, 70)
                self.projectiles.remove(proj)
                continue

            hit_something = False
            for m in self.messes[:]:
                if math.hypot(proj.x - m[0], proj.y - m[1]) < 18:
                    self.messes.remove(m)
                    self.spawn_particles(m[0], m[1], WHITE, 7, 80)
                    p.score += 50
                    self.sfx.play("clean")
                    hit_something = True
                    break
            if hit_something:
                self.projectiles.remove(proj)
                continue

            for e in self.enemies[:]:
                if math.hypot(proj.x - e.x, proj.y - e.y) < e.radius + proj.radius:
                    e.hp -= 1
                    e.hit_flash = 0.14
                    self.spawn_particles(proj.x, proj.y, CYAN, 6, 90)
                    if e.hp <= 0:
                        self.enemies.remove(e)
                        p.score += 100 if e.kind == "ghost" else 120
                        self.sfx.play("enemy_down")
                        self.spawn_particles(
                            e.x, e.y, GHOST_COLOR if e.kind == "ghost" else SLOB_COLOR, 12, 120
                        )
                    else:
                        self.sfx.play("hit")
                    hit_something = True
                    break
            if hit_something:
                self.projectiles.remove(proj)
                continue

            for sp in self.spawners[:]:
                if math.hypot(proj.x - sp.x, proj.y - sp.y) < sp.radius + proj.radius:
                    sp.hp -= 1
                    sp.hit_flash = 0.14
                    self.spawn_particles(proj.x, proj.y, CYAN, 6, 90)
                    if sp.hp <= 0:
                        self.spawners.remove(sp)
                        p.score += 250
                        self.sfx.play("spawner_down")
                        self.spawn_particles(sp.x, sp.y, GOLD, 16, 150)
                        self.notify("MESS GENERATOR DESTROYED! +250")
                    else:
                        self.sfx.play("hit")
                    hit_something = True
                    break
            if hit_something:
                self.projectiles.remove(proj)

        # Pickups & walking over messes
        for pk in self.pickups[:]:
            if math.hypot(p.x - pk[0], p.y - pk[1]) < 22:
                kind = pk[2]
                self.pickups.remove(pk)
                if kind == "K":
                    p.keys += 1
                    self.sfx.play("key")
                    self.notify("FOUND A GOLDEN SUITE KEY!")
                elif kind == "C":
                    p.health = min(p.max_health, p.health + 35)
                    self.sfx.play("pickup")
                    self.notify("FRESH COFFEE! +35 ENERGY")
                elif kind == "B":
                    p.bombs += 1
                    self.sfx.play("key")
                    self.notify("MEGA-FLUSH READY! (PRESS E / SHIFT)")
                elif kind == "T":
                    p.score += 200
                    self.sfx.play("pickup")
                    self.notify("COLLECTED GUEST TIP! +200")
                self.spawn_particles(pk[0], pk[1], GOLD, 10, 100)

        for m in self.messes[:]:
            if math.hypot(p.x - m[0], p.y - m[1]) < 19:
                self.messes.remove(m)
                p.score += 50
                self.sfx.play("clean")
                self.spawn_particles(m[0], m[1], WHITE, 6, 70)

        # Spawners
        max_enemies = min(28, 16 + self.floor_num * 2)
        if len(self.enemies) < max_enemies:
            for sp in self.spawners:
                sp.hit_flash = max(0.0, sp.hit_flash - dt)
                sp.timer -= dt
                if sp.timer <= 0:
                    base_min = max(2.2, 4.4 - self.floor_num * 0.2)
                    base_max = max(3.6, 6.8 - self.floor_num * 0.25)
                    sp.timer = random.uniform(base_min, base_max)
                    ang = random.uniform(0, math.tau)
                    sx = sp.x + math.cos(ang) * 24
                    sy = sp.y + math.sin(ang) * 24
                    if not self.is_blocked(sx, sy, 12):
                        self.enemies.append(Enemy(sx, sy, sp.kind, self.floor_num))

        # Enemies with soft separation to prevent invisible stacking
        sep_dist = 22.0
        sep_dist_sq = sep_dist * sep_dist
        for i, e in enumerate(self.enemies):
            e.hit_flash = max(0.0, e.hit_flash - dt)
            dx = p.x - e.x
            dy = p.y - e.y
            dist = math.hypot(dx, dy) or 1.0
            vx = (dx / dist) * e.speed
            vy = (dy / dist) * e.speed

            for j, other in enumerate(self.enemies):
                if i == j:
                    continue
                sx = e.x - other.x
                sy = e.y - other.y
                d2 = sx * sx + sy * sy
                if 0.0001 < d2 < sep_dist_sq:
                    d = math.sqrt(d2)
                    push = (sep_dist - d) / sep_dist * 90.0
                    vx += (sx / d) * push
                    vy += (sy / d) * push

            self.move_entity(e, vx * dt, vy * dt)

            if e.kind == "guest" and len(self.messes) < 35:
                e.mess_timer -= dt
                if e.mess_timer <= 0:
                    e.mess_timer = random.uniform(4.5, 7.5)
                    self.messes.append([e.x, e.y, random.randint(0, 2)])

            if dist < p.radius + e.radius - 2:
                damage = 18.0 if e.kind == "ghost" else 12.0
                p.health -= damage * dt * 2.2
                p.hurt_flash = 0.15
                if p.hurt_sfx_cd <= 0:
                    self.sfx.play("hurt")
                    p.hurt_sfx_cd = 0.25

        # Elevator Exit -> endless next floor (grants +25 energy bonus)
        if self.exit_pos and math.hypot(p.x - self.exit_pos[0], p.y - self.exit_pos[1]) < 24:
            p.score += 150
            if len(self.messes) == 0:
                p.score += 500
            self.high_score = max(self.high_score, p.score)
            self.sfx.play("elevator")
            self.music.play("stage_clear", loop=False, restart=True)
            self.load_floor(self.floor_num + 1, reset_stats=False, heal_bonus=25)
            # To switch straight into the next floor's loop instead, use:
            # self.play_floor_music(self.floor_num)

    def draw_floor_and_walls(self):
        self.screen.blit(self.static_bg, (0, 0))

        for (c, r) in self.doors:
            x, y = c * TILE_SIZE, r * TILE_SIZE
            pygame.draw.rect(self.screen, (112, 74, 34), (x, y, TILE_SIZE, TILE_SIZE))
            pygame.draw.rect(self.screen, GOLD, (x + 4, y + 4, TILE_SIZE - 8, TILE_SIZE - 8), 2)
            pygame.draw.circle(self.screen, GOLD, (x + TILE_SIZE // 2, y + TILE_SIZE // 2), 5)

        if self.exit_pos:
            ex, ey = int(self.exit_pos[0]), int(self.exit_pos[1])
            pulse = 18 + int(math.sin(self.total_time * 5) * 3)
            pygame.draw.rect(self.screen, (40, 48, 56), (ex - 18, ey - 18, 36, 36), border_radius=4)
            pygame.draw.rect(self.screen, GOLD, (ex - 18, ey - 18, 36, 36), 3, border_radius=4)
            pygame.draw.line(self.screen, GOLD, (ex, ey - 16), (ex, ey + 16), 2)
            lbl = self.font_sm.render("E", True, GREEN)
            self.screen.blit(lbl, (ex - lbl.get_width() // 2, ey - pulse - 6))

    def draw_entities(self):
        for mx, my, variant in self.messes:
            x, y = int(mx), int(my)
            pygame.draw.ellipse(self.screen, MESS_COLOR, (x - 14, y - 8, 28, 16))
            pygame.draw.circle(self.screen, (95, 76, 48), (x - 6, y - 2), 6)
            pygame.draw.circle(self.screen, (150, 128, 86), (x + 5, y + 1), 5)
            if variant == 0:
                pygame.draw.circle(self.screen, (180, 175, 160), (x, y - 4), 4)

        for px, py, kind in self.pickups:
            x, y = int(px), int(py + math.sin(self.total_time * 4 + px) * 2)
            if kind == "K":
                pygame.draw.circle(self.screen, GOLD, (x - 5, y), 6, 2)
                pygame.draw.line(self.screen, GOLD, (x + 1, y), (x + 10, y), 3)
                pygame.draw.line(self.screen, GOLD, (x + 7, y), (x + 7, y + 4), 2)
            elif kind == "C":
                pygame.draw.rect(self.screen, WHITE, (x - 7, y - 6, 13, 14), border_radius=2)
                pygame.draw.rect(self.screen, (95, 58, 36), (x - 6, y - 5, 11, 5))
                pygame.draw.arc(self.screen, WHITE, (x + 4, y - 4, 7, 9), -math.pi / 2, math.pi / 2, 2)
            elif kind == "B":
                pygame.draw.rect(self.screen, CYAN, (x - 6, y - 4, 12, 13), border_radius=3)
                pygame.draw.rect(self.screen, WHITE, (x - 3, y - 9, 6, 5))
            elif kind == "T":
                pygame.draw.circle(self.screen, GOLD, (x, y), 8)
                pygame.draw.circle(self.screen, (255, 240, 160), (x, y), 5, 1)

        for sp in self.spawners:
            x, y = int(sp.x), int(sp.y)
            col = WHITE if sp.hit_flash > 0 else (SPAWNER_GHOST if sp.kind == "ghost" else SPAWNER_GUEST)
            pygame.draw.rect(self.screen, col, (x - 16, y - 16, 32, 32), border_radius=5)
            pygame.draw.rect(self.screen, GOLD, (x - 16, y - 16, 32, 32), 2, border_radius=5)
            lbl = self.font_sm.render("G" if sp.kind == "ghost" else "S", True, WHITE)
            self.screen.blit(lbl, (x - lbl.get_width() // 2, y - lbl.get_height() // 2))

        for e in self.enemies:
            bob = int(math.sin(self.total_time * 6 + e.bob_offset) * 3)
            x, y = int(e.x), int(e.y) + bob
            if e.kind == "ghost":
                col = WHITE if e.hit_flash > 0 else GHOST_COLOR
                pygame.draw.circle(self.screen, col, (x, y - 3), 12)
                pygame.draw.rect(self.screen, col, (x - 12, y - 3, 24, 12))
                pygame.draw.circle(self.screen, (20, 30, 50), (x - 4, y - 4), 2)
                pygame.draw.circle(self.screen, (20, 30, 50), (x + 4, y - 4), 2)
            else:
                col = WHITE if e.hit_flash > 0 else SLOB_COLOR
                pygame.draw.circle(self.screen, col, (x, y), 12)
                pygame.draw.circle(self.screen, (240, 210, 180), (x, y - 5), 7)
                pygame.draw.circle(self.screen, (40, 30, 25), (x - 3, y - 6), 2)
                pygame.draw.circle(self.screen, (40, 30, 25), (x + 3, y - 6), 2)

        p = self.player
        px, py = int(p.x), int(p.y)
        col = RED if p.hurt_flash > 0 else (68, 175, 220)
        pygame.draw.circle(self.screen, col, (px, py), 12)
        pygame.draw.circle(self.screen, WHITE, (px, py - 5), 7)
        nx = px + int(p.dir[0] * 16)
        ny = py + int(p.dir[1] * 16)
        pygame.draw.line(self.screen, CYAN, (px, py), (nx, ny), 5)

        for proj in self.projectiles:
            pygame.draw.circle(self.screen, CYAN, (int(proj.x), int(proj.y)), proj.radius)
            pygame.draw.circle(self.screen, WHITE, (int(proj.x) - 2, int(proj.y) - 2), 2)

        for pt in self.particles:
            pygame.draw.circle(self.screen, pt[5], (int(pt[0]), int(pt[1])), pt[6])

    def draw_hud(self):
        pygame.draw.rect(self.screen, (18, 14, 20), (0, PLAY_H, SCREEN_W, HUD_HEIGHT))
        pygame.draw.line(self.screen, GOLD, (0, PLAY_H), (SCREEN_W, PLAY_H), 2)

        p = self.player
        pygame.draw.rect(self.screen, (60, 30, 30), (20, PLAY_H + 14, 180, 18))
        bar_w = int(180 * (p.health / p.max_health))
        bar_col = GREEN if p.health > 50 else (GOLD if p.health > 25 else RED)
        pygame.draw.rect(self.screen, bar_col, (20, PLAY_H + 14, bar_w, 18))
        pygame.draw.rect(self.screen, WHITE, (20, PLAY_H + 14, 180, 18), 1)

        sfx_tag = "MUTE" if self.sfx.muted else "SFX"
        self.screen.blit(self.font_sm.render(f"ENERGY {int(p.health)}   [{sfx_tag}:M]", True, WHITE), (20, PLAY_H + 38))

        stats = (
            f"FLOOR {self.floor_num:02d}   "
            f"SCORE {p.score:05d}   "
            f"MESS {len(self.messes):02d}   "
            f"KEYS {p.keys}   "
            f"FLUSH {p.bombs}"
        )
        self.screen.blit(self.font_sm.render(stats, True, GOLD), (225, PLAY_H + 14))

        if self.status_timer > 0 and self.status_msg:
            msg = self.font_sm.render(self.status_msg, True, CYAN)
            self.screen.blit(msg, (225, PLAY_H + 38))

    def draw_overlay(self, title, subtitle, prompt):
        self.screen.blit(self.overlay_surf, (0, 0))

        t = self.font_lg.render(title, True, GOLD)
        s = self.font_md.render(subtitle, True, WHITE)
        pr = self.font_sm.render(prompt, True, CYAN)
        self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, 185))
        self.screen.blit(s, (SCREEN_W // 2 - s.get_width() // 2, 260))
        self.screen.blit(pr, (SCREEN_W // 2 - pr.get_width() // 2, 330))

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    if event.key == pygame.K_m:
                        muted = self.sfx.toggle_mute()
                        self.music.set_muted(muted)
                        self.notify("SOUND MUTED" if muted else "SOUND ON", 1.2)
                    elif self.state == "TITLE" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.sfx.play("elevator")
                        self.player.shoot_cooldown = 0.25  # Prevent Space bleed-through
                        self.state = "PLAYING"
                        self.play_floor_music(self.floor_num)
                    elif self.state == "GAME_OVER" and event.key == pygame.K_r:
                        self.load_floor(1, reset_stats=True)
                        self.sfx.play("elevator")
                        self.state = "PLAYING"
                        self.play_floor_music(1)
                    elif self.state == "PLAYING":
                        if event.key in (pygame.K_e, pygame.K_LSHIFT):
                            self.trigger_bomb()
                        elif event.key == pygame.K_r:
                            # Re-roll current floor without granting energy bonus
                            self.load_floor(self.floor_num, reset_stats=False, heal_bonus=0)

            self.update(dt)

            self.screen.fill(BG_COLOR)
            self.draw_floor_and_walls()
            self.draw_entities()
            if self.screen_flash > 0:
                self.flash_surf.fill((180, 245, 255, int(140 * (self.screen_flash / 0.35))))
                self.screen.blit(self.flash_surf, (0, 0))
            self.draw_hud()

            if self.state == "TITLE":
                self.draw_overlay(
                    "GRAND HOTEL CLEANER",
                    "WASD: Move | Space: Shoot | E: Flush | M: Mute",
                    "PRESS ENTER OR SPACE TO START"
                )
            elif self.state == "GAME_OVER":
                self.draw_overlay(
                    "OUT OF ENERGY!",
                    f"Floor {self.floor_num} (Best {self.best_floor})  |  Score {self.player.score} (High {self.high_score})",
                    "PRESS R TO PLAY AGAIN"
                )

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
