"""
Science Park Borås - Innovation Flyer
"En bättre värld genom hållbara innovationer"

A sustainability-themed flying game branded for Science Park Borås.
Navigate through challenges, collect sustainability tokens, and spread innovation!
"""

import pygame
import random
import sys
import os
import json
import math

# --- Science Park Borås Brand Colors ---
COLOR_SPB_RED = (204, 69, 67)        # #CC4543 - Primary accent
COLOR_SPB_NAVY = (32, 31, 37)        # #201F25 - Dark background
COLOR_SPB_YELLOW = (255, 227, 0)     # #FFE300 - Highlight/Gold
COLOR_SPB_WHITE = (255, 255, 255)    # #FFFFFF - Text/Light elements
COLOR_SPB_LIGHT_BG = (245, 245, 250) # Light background variant
COLOR_SPB_ORANGE = (249, 104, 30)    # #F9681E - Secondary orange
COLOR_SPB_BLUE = (39, 89, 248)       # #2759F8 - Secondary blue
COLOR_SPB_GREEN = (138, 194, 128)    # #8AC280 - Secondary green

# --- Game Constants ---
SCREEN_WIDTH = 700
SCREEN_HEIGHT = 800
FPS = 60

# Derived colors
COLOR_BG = COLOR_SPB_NAVY
COLOR_STAR = (100, 150, 200)         # Innovation sparks
COLOR_SHIP = COLOR_SPB_WHITE
COLOR_THRUST = COLOR_SPB_YELLOW
COLOR_THRUST_CORE = COLOR_SPB_RED
COLOR_OBSTACLE = (60, 59, 70)        # Challenges/barriers
COLOR_UI = COLOR_SPB_WHITE
COLOR_ACCENT = COLOR_SPB_YELLOW

# Physics
GRAVITY = 0.22
THRUST_POWER = 0.55
GAME_SPEED = 5

# Game Settings
OBSTACLE_WIDTH = 50
GAP_SIZE = 200
OBSTACLE_SPAWN_RATE = 140
COLLECTIBLE_SPAWN_RATE = 180
if getattr(sys, 'frozen', False):
    _EXE_DIR = os.path.dirname(sys.executable)
    _DATA_DIR = sys._MEIPASS  # PyInstaller temp extraction dir
else:
    _EXE_DIR = os.path.dirname(__file__)
    _DATA_DIR = os.path.dirname(__file__)
HIGHSCORE_FILE = os.path.join(_EXE_DIR, "spb_innovation_highscores.json")
ASSETS_DIR = os.path.join(_DATA_DIR, "assets_spb")


class MusicManager:
    """Manages background music from file."""

    def __init__(self):
        self.enabled = True
        self._loaded = False
        music_path = os.path.join(ASSETS_DIR, "music.ogg")
        try:
            if os.path.exists(music_path):
                pygame.mixer.music.load(music_path)
                pygame.mixer.music.set_volume(0.3)
                self._loaded = True
                print("  - music: OK")
            else:
                print(f"  - music: file not found ({music_path})")
        except Exception as e:
            print(f"  - music: FAILED ({e})")

    def play(self):
        if self.enabled and self._loaded:
            try:
                pygame.mixer.music.play(loops=-1)
            except Exception as e:
                print(f"Error playing music: {e}")

    def stop(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def toggle(self):
        self.enabled = not self.enabled
        if self.enabled:
            self.play()
        else:
            self.stop()
        return self.enabled

    def is_playing(self):
        try:
            return pygame.mixer.music.get_busy()
        except Exception:
            return False


class SoundManager:
    """Manages game sounds loaded from WAV files."""

    SOUND_FILES = {
        'thrust': ('thrust.wav', 0.6),
        'collect': ('collect.wav', 0.7),
        'crash': ('crash.wav', 0.8),
        'menu': ('menu.wav', 0.5),
        'levelup': ('levelup.wav', 0.7),
        'combo': ('combo.wav', 0.5),
    }

    def __init__(self):
        self.enabled = True
        self.sounds = {}

        try:
            pygame.mixer.pre_init(22050, -16, 2, 512)
            pygame.mixer.init()
        except pygame.error as e:
            print(f"Warning: Could not initialize audio: {e}")
            self.enabled = False
            return

        self._load_sounds()
        self.music = MusicManager()

    def _load_sounds(self):
        print("Loading sounds...")
        for name, (filename, volume) in self.SOUND_FILES.items():
            path = os.path.join(ASSETS_DIR, filename)
            try:
                if os.path.exists(path):
                    sound = pygame.mixer.Sound(path)
                    sound.set_volume(volume)
                    self.sounds[name] = sound
                    print(f"  - {name}: OK")
                else:
                    print(f"  - {name}: file not found ({path})")
            except Exception as e:
                print(f"  - {name}: FAILED ({e})")

    def play(self, sound_name):
        if self.enabled and sound_name in self.sounds:
            try:
                self.sounds[sound_name].play()
            except Exception as e:
                print(f"Error playing {sound_name}: {e}")

    def toggle(self):
        self.enabled = not self.enabled
        if self.enabled and self.sounds.get('menu'):
            self.sounds['menu'].play()
        return self.enabled


class Particle:
    """Particle for visual effects."""

    def __init__(self, x, y, color, velocity=None, lifetime=30, size=3):
        self.x = x
        self.y = y
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size

        if velocity:
            self.vx, self.vy = velocity
        else:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 4)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.08
        self.lifetime -= 1
        return self.lifetime > 0

    def draw(self, surface):
        alpha = self.lifetime / self.max_lifetime
        size = max(1, int(self.size * alpha))
        color = tuple(int(c * alpha) for c in self.color)
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), size)


class ParticleSystem:
    """Manages particles."""

    def __init__(self):
        self.particles = []

    def emit_thrust(self, x, y):
        for _ in range(2):
            vx = random.uniform(-3, -1)
            vy = random.uniform(-1, 1)
            color = random.choice([COLOR_SPB_YELLOW, COLOR_SPB_RED, (255, 200, 100)])
            self.particles.append(Particle(x, y, color, (vx, vy), lifetime=15, size=4))

    def emit_collect(self, x, y):
        for _ in range(15):
            color = random.choice([COLOR_SPB_YELLOW, COLOR_SPB_WHITE, (200, 255, 200)])
            self.particles.append(Particle(x, y, color, lifetime=30, size=4))

    def emit_crash(self, x, y):
        for _ in range(40):
            color = random.choice([COLOR_SPB_RED, (255, 150, 100), COLOR_SPB_YELLOW])
            self.particles.append(Particle(x, y, color, lifetime=45, size=5))

    def emit_innovation_spark(self, x, y):
        for _ in range(5):
            color = random.choice([COLOR_SPB_YELLOW, COLOR_SPB_WHITE])
            self.particles.append(Particle(x, y, color, lifetime=20, size=2))

    def update(self):
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)

    def clear(self):
        self.particles = []


class InnovationSpark:
    """Background spark representing innovation/ideas."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.size = random.randint(1, 3)
        self.speed = random.uniform(0.3, 1.5)
        self.brightness = random.randint(80, 150)
        self.phase = random.uniform(0, 2 * math.pi)
        # Some sparks are yellow (innovation), some are blue-ish
        self.is_yellow = random.random() < 0.3

    def update(self):
        self.x -= self.speed
        self.phase += 0.15
        if self.x < 0:
            self.x = SCREEN_WIDTH
            self.y = random.randint(0, SCREEN_HEIGHT)
            self.is_yellow = random.random() < 0.3

    def draw(self, surface):
        pulse = 0.6 + 0.4 * math.sin(self.phase)
        brightness = int(self.brightness * pulse)
        if self.is_yellow:
            color = (brightness, int(brightness * 0.9), 0)
        else:
            color = (int(brightness * 0.4), int(brightness * 0.6), brightness)
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.size)


class Obstacle:
    """Represents challenges/barriers to innovation."""

    def __init__(self, x):
        self.x = x
        self.width = OBSTACLE_WIDTH
        min_y = SCREEN_HEIGHT // 5
        max_y = SCREEN_HEIGHT - SCREEN_HEIGHT // 5 - GAP_SIZE
        self.gap_y = random.randint(min_y, max_y)
        self.passed = False

        # Visual details
        self.stripes = [(random.randint(5, self.width - 5), random.randint(10, 30))
                        for _ in range(4)]

    def update(self):
        self.x -= GAME_SPEED

    def draw(self, surface):
        # Top barrier
        top_rect = pygame.Rect(self.x, 0, self.width, self.gap_y)
        bottom_y = self.gap_y + GAP_SIZE
        bottom_rect = pygame.Rect(self.x, bottom_y, self.width, SCREEN_HEIGHT - bottom_y)

        # Main color
        pygame.draw.rect(surface, COLOR_OBSTACLE, top_rect)
        pygame.draw.rect(surface, COLOR_OBSTACLE, bottom_rect)

        # Red warning stripes (challenges)
        stripe_color = (COLOR_SPB_RED[0] // 2, COLOR_SPB_RED[1] // 2, COLOR_SPB_RED[2] // 2)
        for offset, length in self.stripes:
            if self.gap_y > 20:
                pygame.draw.line(surface, stripe_color,
                               (self.x + offset, 10),
                               (self.x + offset, min(10 + length, self.gap_y - 5)), 3)
            if SCREEN_HEIGHT - bottom_y > 20:
                pygame.draw.line(surface, stripe_color,
                               (self.x + offset, bottom_y + 10),
                               (self.x + offset, min(bottom_y + 10 + length, SCREEN_HEIGHT - 5)), 3)

        # Edge glow
        pygame.draw.line(surface, (80, 79, 90), (self.x + self.width - 1, 0),
                        (self.x + self.width - 1, self.gap_y), 2)
        pygame.draw.line(surface, (80, 79, 90), (self.x + self.width - 1, bottom_y),
                        (self.x + self.width - 1, SCREEN_HEIGHT), 2)

    def get_gap_center(self):
        return self.gap_y + GAP_SIZE // 2


class GravityZone:
    """Special zones that affect gravity - blue (low) or green (high)."""

    def __init__(self, x, zone_type='low'):
        self.x = x
        self.width = random.randint(150, 250)  # Random width
        self.zone_type = zone_type  # 'low' or 'high'
        self.alpha_phase = random.uniform(0, 2 * math.pi)

        if zone_type == 'low':
            self.color = COLOR_SPB_BLUE
            self.gravity_modifier = 0.4  # 40% of normal gravity
            self.label = "Låg gravitation"
        else:
            self.color = COLOR_SPB_GREEN
            self.gravity_modifier = 1.8  # 180% of normal gravity
            self.label = "Hög gravitation"

    def update(self):
        self.x -= GAME_SPEED
        self.alpha_phase += 0.05

    def draw(self, surface):
        # Pulsing alpha for visual effect
        base_alpha = 30 + int(15 * math.sin(self.alpha_phase))

        # Create semi-transparent zone
        zone_surf = pygame.Surface((self.width, SCREEN_HEIGHT), pygame.SRCALPHA)
        zone_color = (*self.color[:3], base_alpha)
        zone_surf.fill(zone_color)

        # Add some visual stripes/pattern
        stripe_alpha = base_alpha + 20
        stripe_color = (*self.color[:3], stripe_alpha)
        for i in range(0, SCREEN_HEIGHT, 40):
            offset = int(10 * math.sin(self.alpha_phase + i * 0.05))
            pygame.draw.line(zone_surf, stripe_color,
                           (offset, i), (self.width + offset, i + 20), 2)

        surface.blit(zone_surf, (int(self.x), 0))

        # Draw edge lines
        edge_color = (*self.color[:3], 100)
        pygame.draw.line(surface, edge_color,
                        (int(self.x), 0), (int(self.x), SCREEN_HEIGHT), 2)
        pygame.draw.line(surface, edge_color,
                        (int(self.x + self.width), 0), (int(self.x + self.width), SCREEN_HEIGHT), 2)

    def contains(self, x):
        """Check if x position is inside this zone."""
        return self.x < x < self.x + self.width

    def is_offscreen(self):
        return self.x + self.width < 0


class Collectible:
    """Sustainability tokens - recycling, green energy, circular economy, tech symbols."""

    TYPES = ['recycle', 'leaf', 'lightbulb', 'circular', 'tech']

    # Colors for each type from SPB brand palette
    TYPE_COLORS = {
        'recycle': COLOR_SPB_GREEN,      # Green for recycling
        'leaf': COLOR_SPB_GREEN,         # Green for nature
        'lightbulb': COLOR_SPB_YELLOW,   # Yellow for innovation/energy
        'circular': COLOR_SPB_ORANGE,    # Orange for circular economy
        'tech': COLOR_SPB_BLUE,          # Blue for technology/digital
    }

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.type = random.choice(self.TYPES)
        self.radius = 15
        self.rotation = random.uniform(0, 2 * math.pi)
        self.collected = False
        self.pulse_phase = random.uniform(0, 2 * math.pi)
        self.color = self.TYPE_COLORS.get(self.type, COLOR_SPB_YELLOW)

        # Point values
        self.points = {'recycle': 5, 'leaf': 3, 'lightbulb': 10, 'circular': 7, 'tech': 8}

    def update(self):
        self.x -= GAME_SPEED
        self.rotation += 0.05
        self.pulse_phase += 0.1

    def draw(self, surface):
        if self.collected:
            return

        # Pulsing glow
        pulse = 0.8 + 0.2 * math.sin(self.pulse_phase)
        glow_radius = int(self.radius * 1.5 * pulse)

        # Glow effect - use the collectible's color
        glow_surf = pygame.Surface((glow_radius * 2 + 4, glow_radius * 2 + 4), pygame.SRCALPHA)
        glow_color = (*self.color[:3], 50)
        pygame.draw.circle(glow_surf, glow_color, (glow_radius + 2, glow_radius + 2), glow_radius)
        surface.blit(glow_surf, (int(self.x) - glow_radius - 2, int(self.y) - glow_radius - 2))

        # Main circle - use the collectible's color
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, COLOR_SPB_NAVY, (int(self.x), int(self.y)), self.radius - 3)

        # Draw symbol
        cx, cy = int(self.x), int(self.y)

        if self.type == 'recycle':
            # Three arrows in triangle
            for i in range(3):
                angle = self.rotation + i * (2 * math.pi / 3)
                x1 = cx + math.cos(angle) * 8
                y1 = cy + math.sin(angle) * 8
                x2 = cx + math.cos(angle + 0.5) * 5
                y2 = cy + math.sin(angle + 0.5) * 5
                pygame.draw.line(surface, self.color, (x1, y1), (x2, y2), 2)

        elif self.type == 'leaf':
            # Simple leaf shape
            points = []
            for i in range(8):
                angle = self.rotation + i * (math.pi / 4)
                r = 6 if i % 2 == 0 else 10
                points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
            pygame.draw.polygon(surface, self.color, points)

        elif self.type == 'lightbulb':
            # Innovation lightbulb
            pygame.draw.circle(surface, self.color, (cx, cy - 2), 6)
            pygame.draw.rect(surface, self.color, (cx - 3, cy + 4, 6, 4))

        elif self.type == 'circular':
            # Circular economy - two curved arrows
            pygame.draw.arc(surface, self.color,
                          (cx - 7, cy - 7, 14, 14), 0, math.pi, 2)
            pygame.draw.arc(surface, self.color,
                          (cx - 7, cy - 7, 14, 14), math.pi, 2 * math.pi, 2)

        elif self.type == 'tech':
            # Technology/digital - circuit-like pattern
            pygame.draw.line(surface, self.color, (cx - 6, cy), (cx + 6, cy), 2)
            pygame.draw.line(surface, self.color, (cx, cy - 6), (cx, cy + 6), 2)
            pygame.draw.circle(surface, self.color, (cx - 6, cy), 3)
            pygame.draw.circle(surface, self.color, (cx + 6, cy), 3)
            pygame.draw.circle(surface, self.color, (cx, cy - 6), 3)
            pygame.draw.circle(surface, self.color, (cx, cy + 6), 3)

    def get_points(self):
        return self.points.get(self.type, 1)


class InnovationShip:
    """The player's sustainable innovation vessel."""

    def __init__(self):
        self.width = 45
        self.height = 28
        self.reset()

    def reset(self):
        self.x = 120
        self.y = SCREEN_HEIGHT // 2
        self.velocity = 0
        self.angle = 0

    def thrust(self):
        self.velocity -= THRUST_POWER

    def update(self, gravity_modifier=1.0):
        self.velocity += GRAVITY * gravity_modifier
        self.y += self.velocity

        # Smooth rotation
        target_angle = max(-30, min(30, self.velocity * 6))
        self.angle += (target_angle - self.angle) * 0.12

        # Boundaries
        if self.y + self.height > SCREEN_HEIGHT:
            self.y = SCREEN_HEIGHT - self.height
            self.velocity = 0
        if self.y < 0:
            self.y = 0
            self.velocity = 0

    def draw(self, surface, is_thrusting):
        cx = self.x + self.width // 2
        cy = self.y + self.height // 2
        rad = math.radians(self.angle)

        # Ship body - sleek eco-design
        ship_points = [
            (self.width // 2 + 5, 0),              # Nose
            (self.width // 4, -self.height // 2),   # Top wing
            (-self.width // 2, -self.height // 4),  # Top back
            (-self.width // 2 + 8, 0),              # Engine
            (-self.width // 2, self.height // 4),   # Bottom back
            (self.width // 4, self.height // 2),    # Bottom wing
        ]

        rotated = []
        for px, py in ship_points:
            rx = px * math.cos(rad) - py * math.sin(rad) + cx
            ry = px * math.sin(rad) + py * math.cos(rad) + cy
            rotated.append((rx, ry))

        # Main body
        pygame.draw.polygon(surface, COLOR_SPB_WHITE, rotated)

        # SPB Red accent stripe
        stripe_points = [
            (self.width // 4, -2),
            (-self.width // 3, -2),
            (-self.width // 3, 2),
            (self.width // 4, 2),
        ]
        rotated_stripe = []
        for px, py in stripe_points:
            rx = px * math.cos(rad) - py * math.sin(rad) + cx
            ry = px * math.sin(rad) + py * math.cos(rad) + cy
            rotated_stripe.append((rx, ry))
        pygame.draw.polygon(surface, COLOR_SPB_RED, rotated_stripe)

        # Cockpit (yellow glow)
        cockpit_offset_x = self.width // 5
        cockpit_x = cockpit_offset_x * math.cos(rad) + cx
        cockpit_y = cockpit_offset_x * math.sin(rad) + cy
        pygame.draw.circle(surface, COLOR_SPB_YELLOW, (int(cockpit_x), int(cockpit_y)), 5)
        pygame.draw.circle(surface, COLOR_SPB_WHITE, (int(cockpit_x), int(cockpit_y)), 3)

        # Thruster flame (sustainable energy - yellow/green)
        if is_thrusting:
            flame_len = random.randint(15, 30)
            flame_points = [
                (-self.width // 2 + 8, -6),
                (-self.width // 2 - flame_len, 0),
                (-self.width // 2 + 8, 6)
            ]
            rotated_flame = []
            for px, py in flame_points:
                rx = px * math.cos(rad) - py * math.sin(rad) + cx
                ry = px * math.sin(rad) + py * math.cos(rad) + cy
                rotated_flame.append((rx, ry))

            pygame.draw.polygon(surface, COLOR_SPB_YELLOW, rotated_flame)

            # Inner flame
            inner_len = flame_len * 0.5
            inner_points = [
                (-self.width // 2 + 8, -3),
                (-self.width // 2 - inner_len, 0),
                (-self.width // 2 + 8, 3)
            ]
            rotated_inner = []
            for px, py in inner_points:
                rx = px * math.cos(rad) - py * math.sin(rad) + cx
                ry = px * math.sin(rad) + py * math.cos(rad) + cy
                rotated_inner.append((rx, ry))
            pygame.draw.polygon(surface, (255, 255, 200), rotated_inner)

    def get_center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)

    def get_rect(self):
        return pygame.Rect(self.x + 5, self.y + 3, self.width - 10, self.height - 6)


class HighscoreManager:
    """Manages highscores with innovator names."""

    def __init__(self, max_entries=10):
        self.max_entries = max_entries
        self.scores = self._load()

    def _load(self):
        if os.path.exists(HIGHSCORE_FILE):
            try:
                with open(HIGHSCORE_FILE, 'r') as f:
                    return json.load(f).get('innovators', [])
            except:
                pass
        return []

    def _save(self):
        with open(HIGHSCORE_FILE, 'w') as f:
            json.dump({'innovators': self.scores}, f, indent=2)

    def is_highscore(self, score):
        if len(self.scores) < self.max_entries:
            return score > 0
        return score > self.scores[-1]['score']

    def add_score(self, name, score):
        self.scores.append({'name': name, 'score': score})
        self.scores.sort(key=lambda x: x['score'], reverse=True)
        self.scores = self.scores[:self.max_entries]
        self._save()

    def get_top_score(self):
        return self.scores[0]['score'] if self.scores else 0

    def get_scores(self):
        return self.scores


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Science Park Borås - Innovation Flyer")
        self.clock = pygame.time.Clock()

        # Fonts (Space Mono style - using monospace)
        self.title_font = pygame.font.SysFont("Consolas", 42, bold=True)
        self.font = pygame.font.SysFont("Consolas", 26, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 18)
        self.tiny_font = pygame.font.SysFont("Arial", 14)

        # Systems
        self.sound = SoundManager()
        self.particles = ParticleSystem()
        self.highscores = HighscoreManager()

        self.state = "MENU"
        self.player_name = ""
        self.reset_game()

    def reset_game(self):
        self.ship = InnovationShip()
        self.obstacles = []
        self.collectibles = []
        self.gravity_zones = []
        self.sparks = [InnovationSpark() for _ in range(60)]
        self.frame_count = 0
        self.score = 0
        self.collected_items = 0
        self.particles.clear()
        self.thrust_cooldown = 0
        self.level = 1
        self.obstacles_passed = 0
        self.current_gravity_modifier = 1.0  # Normal gravity

        # Combo system
        self.combo_count = 0
        self.combo_timer = 0  # Frames since last collect
        self.combo_timeout = 120  # 2 seconds at 60 FPS to keep combo
        self.max_combo = 0
        self.combo_display_timer = 0  # For showing combo popup

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if self.state == "NAME_INPUT":
                    self._handle_name_input(event)

                elif self.state == "MENU":
                    if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_RETURN):
                        self.sound.play('menu')
                        self.state = "PLAYING"
                        self.reset_game()
                        # Start music when game starts
                        if hasattr(self.sound, 'music'):
                            self.sound.music.play()
                    elif event.key == pygame.K_d:
                        self.sound.play('menu')
                        self.state = "DEMO"
                        self.reset_game()
                        if hasattr(self.sound, 'music'):
                            self.sound.music.play()
                    elif event.key == pygame.K_h:
                        self.sound.play('menu')
                        self.state = "HIGHSCORES"
                    elif event.key == pygame.K_m:
                        self.sound.toggle()
                    elif event.key == pygame.K_n:
                        # Toggle music separately
                        if hasattr(self.sound, 'music'):
                            self.sound.music.toggle()

                elif self.state == "PLAYING":
                    if event.key in (pygame.K_SPACE, pygame.K_UP):
                        self.ship.thrust()
                        self.sound.play('thrust')
                    elif event.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                        if hasattr(self.sound, 'music'):
                            self.sound.music.stop()
                    elif event.key == pygame.K_n:
                        if hasattr(self.sound, 'music'):
                            self.sound.music.toggle()

                elif self.state == "GAMEOVER":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.state = "MENU"

                elif self.state == "DEMO":
                    if event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                        self.state = "MENU"
                        self.reset_game()
                        if hasattr(self.sound, 'music'):
                            self.sound.music.stop()
                    elif event.key == pygame.K_n:
                        if hasattr(self.sound, 'music'):
                            self.sound.music.toggle()

                elif self.state == "HIGHSCORES":
                    if event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                        self.state = "MENU"

    def _handle_name_input(self, event):
        if event.key == pygame.K_RETURN:
            if len(self.player_name) > 0:
                self.highscores.add_score(self.player_name, self.score)
                self.player_name = ""
                self.state = "GAMEOVER"
                self.sound.play('menu')
        elif event.key == pygame.K_BACKSPACE:
            self.player_name = self.player_name[:-1]
        elif event.key == pygame.K_ESCAPE:
            self.player_name = ""
            self.state = "GAMEOVER"
        elif len(self.player_name) < 15:
            if event.unicode.isalnum() or event.unicode in " _-åäöÅÄÖ":
                self.player_name += event.unicode

    def update_demo_ai(self):
        ship_center_y = self.ship.y + self.ship.height / 2
        target_y = SCREEN_HEIGHT // 2

        # Find next gap
        for obs in self.obstacles:
            if obs.x + obs.width > self.ship.x - 20:
                target_y = obs.get_gap_center()
                break

        # Also try to collect nearby collectibles
        for col in self.collectibles:
            if not col.collected and abs(col.x - self.ship.x) < 150:
                target_y = (target_y + col.y) / 2

        # Adjust prediction based on gravity
        prediction_factor = 5 * self.current_gravity_modifier
        predicted_y = ship_center_y + self.ship.velocity * prediction_factor

        # Adjust threshold based on gravity (need to thrust more in high gravity)
        threshold = 15 if self.current_gravity_modifier <= 1.0 else 10

        if predicted_y > target_y + threshold:
            self.ship.thrust()
            if self.thrust_cooldown <= 0:
                self.particles.emit_thrust(self.ship.x, self.ship.y + self.ship.height // 2)
                self.thrust_cooldown = 3

    def update(self):
        # Update sparks
        for spark in self.sparks:
            spark.update()

        self.particles.update()

        if self.thrust_cooldown > 0:
            self.thrust_cooldown -= 1

        if self.state == "PLAYING":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_SPACE] or keys[pygame.K_UP]:
                self.ship.thrust()
                if self.thrust_cooldown <= 0:
                    self.particles.emit_thrust(self.ship.x, self.ship.y + self.ship.height // 2)
                    self.thrust_cooldown = 3

            # Calculate gravity modifier based on ship position in zones
            ship_center_x = self.ship.x + self.ship.width // 2
            self.current_gravity_modifier = 1.0
            for zone in self.gravity_zones:
                if zone.contains(ship_center_x):
                    self.current_gravity_modifier = zone.gravity_modifier
                    break

            self.ship.update(self.current_gravity_modifier)

            # Update gravity zones
            for zone in self.gravity_zones[:]:
                zone.update()
                if zone.is_offscreen():
                    self.gravity_zones.remove(zone)

            # Spawn obstacles
            if self.frame_count % OBSTACLE_SPAWN_RATE == 0:
                self.obstacles.append(Obstacle(SCREEN_WIDTH))

                # Randomly spawn a gravity zone between obstacles (30% chance)
                if random.random() < 0.30:
                    zone_type = random.choice(['low', 'high'])
                    self.gravity_zones.append(GravityZone(SCREEN_WIDTH + 60, zone_type))

            # Spawn collectibles
            if self.frame_count % COLLECTIBLE_SPAWN_RATE == 0 and len(self.obstacles) > 0:
                last_obs = self.obstacles[-1]
                col_y = last_obs.get_gap_center() + random.randint(-50, 50)
                self.collectibles.append(Collectible(SCREEN_WIDTH + 50, col_y))

            self.frame_count += 1

            # Update obstacles
            ship_rect = self.ship.get_rect()
            for obs in self.obstacles[:]:
                obs.update()

                if not obs.passed and obs.x + obs.width < self.ship.x:
                    self.score += 10
                    obs.passed = True
                    self.obstacles_passed += 1
                    self.particles.emit_innovation_spark(self.ship.x + self.ship.width, self.ship.y)

                    # Level up every 5 obstacles
                    if self.obstacles_passed % 5 == 0:
                        self.level += 1
                        self.sound.play('levelup')

                if obs.x + obs.width < 0:
                    self.obstacles.remove(obs)

                # Collision
                top_rect = pygame.Rect(obs.x, 0, obs.width, obs.gap_y)
                bottom_rect = pygame.Rect(obs.x, obs.gap_y + GAP_SIZE, obs.width, SCREEN_HEIGHT)

                if ship_rect.colliderect(top_rect) or ship_rect.colliderect(bottom_rect):
                    self._game_over()

            # Update collectibles
            for col in self.collectibles[:]:
                col.update()

                if col.x + col.radius < 0:
                    self.collectibles.remove(col)
                    continue

                if not col.collected:
                    dist = math.sqrt((col.x - (self.ship.x + self.ship.width // 2)) ** 2 +
                                    (col.y - (self.ship.y + self.ship.height // 2)) ** 2)
                    if dist < col.radius + 15:
                        col.collected = True
                        self.collected_items += 1

                        # Combo system
                        if self.combo_timer < self.combo_timeout:
                            self.combo_count += 1
                            if self.combo_count > 1:
                                self.sound.play('combo')
                                self.combo_display_timer = 60  # Show combo for 1 second
                        else:
                            self.combo_count = 1

                        self.combo_timer = 0
                        self.max_combo = max(self.max_combo, self.combo_count)

                        # Calculate points with combo multiplier
                        base_points = col.get_points()
                        combo_multiplier = min(self.combo_count, 5)  # Max 5x multiplier
                        points = base_points * combo_multiplier
                        self.score += points

                        self.sound.play('collect')
                        self.particles.emit_collect(col.x, col.y)

            # Update combo timer
            self.combo_timer += 1
            if self.combo_timer >= self.combo_timeout and self.combo_count > 0:
                self.combo_count = 0

            if self.combo_display_timer > 0:
                self.combo_display_timer -= 1

            # Floor/ceiling collision
            if self.ship.y <= 0 or self.ship.y + self.ship.height >= SCREEN_HEIGHT:
                self._game_over()

        elif self.state == "DEMO":
            self.update_demo_ai()

            # Calculate gravity modifier for demo too
            ship_center_x = self.ship.x + self.ship.width // 2
            self.current_gravity_modifier = 1.0
            for zone in self.gravity_zones:
                if zone.contains(ship_center_x):
                    self.current_gravity_modifier = zone.gravity_modifier
                    break

            self.ship.update(self.current_gravity_modifier)

            # Update gravity zones
            for zone in self.gravity_zones[:]:
                zone.update()
                if zone.is_offscreen():
                    self.gravity_zones.remove(zone)

            if self.frame_count % OBSTACLE_SPAWN_RATE == 0:
                self.obstacles.append(Obstacle(SCREEN_WIDTH))

                # Spawn gravity zones in demo too
                if random.random() < 0.30:
                    zone_type = random.choice(['low', 'high'])
                    self.gravity_zones.append(GravityZone(SCREEN_WIDTH + 60, zone_type))

            if self.frame_count % COLLECTIBLE_SPAWN_RATE == 0 and len(self.obstacles) > 0:
                last_obs = self.obstacles[-1]
                col_y = last_obs.get_gap_center() + random.randint(-40, 40)
                self.collectibles.append(Collectible(SCREEN_WIDTH + 50, col_y))

            self.frame_count += 1

            ship_rect = self.ship.get_rect()
            for obs in self.obstacles[:]:
                obs.update()

                if not obs.passed and obs.x + obs.width < self.ship.x:
                    self.score += 10
                    obs.passed = True

                if obs.x + obs.width < 0:
                    self.obstacles.remove(obs)

                top_rect = pygame.Rect(obs.x, 0, obs.width, obs.gap_y)
                bottom_rect = pygame.Rect(obs.x, obs.gap_y + GAP_SIZE, obs.width, SCREEN_HEIGHT)

                if ship_rect.colliderect(top_rect) or ship_rect.colliderect(bottom_rect):
                    cx, cy = self.ship.get_center()
                    self.particles.emit_crash(cx, cy)
                    self.reset_game()
                    break

            for col in self.collectibles[:]:
                col.update()
                if col.x < -20:
                    self.collectibles.remove(col)
                    continue

                if not col.collected:
                    dist = math.sqrt((col.x - (self.ship.x + self.ship.width // 2)) ** 2 +
                                    (col.y - (self.ship.y + self.ship.height // 2)) ** 2)
                    if dist < col.radius + 15:
                        col.collected = True
                        self.score += col.get_points()
                        self.particles.emit_collect(col.x, col.y)

    def _game_over(self):
        self.sound.play('crash')
        cx, cy = self.ship.get_center()
        self.particles.emit_crash(cx, cy)

        # Stop music
        if hasattr(self.sound, 'music'):
            self.sound.music.stop()

        if self.highscores.is_highscore(self.score):
            self.state = "NAME_INPUT"
            self.player_name = ""
        else:
            self.state = "GAMEOVER"

    def draw_text_centered(self, text, font, color, y_offset=0):
        surface = font.render(text, True, color)
        rect = surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + y_offset))
        self.screen.blit(surface, rect)

    def draw(self):
        self.screen.fill(COLOR_BG)

        # Draw innovation sparks (background)
        for spark in self.sparks:
            spark.draw(self.screen)

        # Draw gravity zones (behind obstacles)
        for zone in self.gravity_zones:
            zone.draw(self.screen)

        # Draw obstacles
        for obs in self.obstacles:
            obs.draw(self.screen)

        # Draw collectibles
        for col in self.collectibles:
            col.draw(self.screen)

        # Draw particles
        self.particles.draw(self.screen)

        # Draw ship
        if self.state not in ("GAMEOVER", "NAME_INPUT") or self.frame_count % 10 < 5:
            keys = pygame.key.get_pressed()
            is_thrusting = (self.state == "PLAYING" and (keys[pygame.K_SPACE] or keys[pygame.K_UP])) or self.state == "DEMO"
            self.ship.draw(self.screen, is_thrusting)

        # UI based on state
        if self.state in ("PLAYING", "DEMO"):
            self._draw_game_ui()

        elif self.state == "MENU":
            self._draw_menu()

        elif self.state == "GAMEOVER":
            self._draw_gameover()

        elif self.state == "NAME_INPUT":
            self._draw_name_input()

        elif self.state == "HIGHSCORES":
            self._draw_highscores()

        pygame.display.flip()

    def _draw_game_ui(self):
        # Score
        score_text = self.font.render(f"POÄNG: {self.score}", True, COLOR_SPB_YELLOW)
        self.screen.blit(score_text, (20, 20))

        # Level
        level_text = self.small_font.render(f"Nivå {self.level}", True, COLOR_SPB_WHITE)
        self.screen.blit(level_text, (20, 55))

        # Progress bar to next level (5 obstacles per level)
        progress = self.obstacles_passed % 5
        bar_width = 100
        bar_height = 8
        bar_x = 20
        bar_y = 78
        # Background
        pygame.draw.rect(self.screen, (50, 50, 60), (bar_x, bar_y, bar_width, bar_height), border_radius=4)
        # Progress fill
        fill_width = int((progress / 5) * bar_width)
        if fill_width > 0:
            pygame.draw.rect(self.screen, COLOR_SPB_YELLOW, (bar_x, bar_y, fill_width, bar_height), border_radius=4)
        # Border
        pygame.draw.rect(self.screen, (80, 80, 90), (bar_x, bar_y, bar_width, bar_height), 1, border_radius=4)
        # Label
        progress_label = self.tiny_font.render(f"{progress}/5 till nivå {self.level + 1}", True, (120, 120, 120))
        self.screen.blit(progress_label, (bar_x + bar_width + 10, bar_y - 2))

        # Collected items
        items_text = self.tiny_font.render(f"Insamlade: {self.collected_items}", True, (150, 150, 150))
        self.screen.blit(items_text, (20, 95))

        # Best score
        best_text = self.tiny_font.render(f"Bäst: {self.highscores.get_top_score()}", True, (100, 100, 100))
        self.screen.blit(best_text, (20, 112))

        # Combo counter (show when active or fading)
        if self.combo_count > 1 or self.combo_display_timer > 0:
            combo_alpha = 255 if self.combo_count > 1 else int(255 * (self.combo_display_timer / 60))
            combo_text = f"COMBO x{max(self.combo_count, 1)}!"

            # Color changes for high combos
            if self.combo_count >= 5:
                combo_color = COLOR_SPB_RED  # Max combo!
            elif self.combo_count >= 3:
                combo_color = COLOR_SPB_ORANGE
            else:
                combo_color = COLOR_SPB_YELLOW

            combo_surf = self.font.render(combo_text, True, combo_color)

            # Position near collected items area
            combo_rect = combo_surf.get_rect(topleft=(20, 135))

            # Draw background with alpha fade
            bg_rect = combo_rect.inflate(16, 8)
            bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            bg_surface.fill((*combo_color[:3], min(150, combo_alpha)))
            self.screen.blit(bg_surface, bg_rect.topleft)

            # Draw text with alpha
            text_surface = pygame.Surface(combo_surf.get_size(), pygame.SRCALPHA)
            text_surface.blit(combo_surf, (0, 0))
            text_surface.set_alpha(combo_alpha)
            self.screen.blit(text_surface, combo_rect)

        # Mini-map (top right corner)
        self._draw_minimap()

        # Gravity indicator
        if self.current_gravity_modifier != 1.0:
            if self.current_gravity_modifier < 1.0:
                grav_text = "↑ LÅG GRAVITATION ↑"
                grav_color = COLOR_SPB_BLUE
            else:
                grav_text = "↓ HÖG GRAVITATION ↓"
                grav_color = COLOR_SPB_GREEN
            grav_surf = self.small_font.render(grav_text, True, COLOR_SPB_WHITE)
            grav_rect = grav_surf.get_rect(center=(SCREEN_WIDTH // 2, 30))
            # Draw semi-transparent background box
            box_rect = grav_rect.inflate(20, 10)
            box_surface = pygame.Surface((box_rect.width, box_rect.height), pygame.SRCALPHA)
            box_surface.fill((*grav_color[:3], 180))
            self.screen.blit(box_surface, box_rect.topleft)
            pygame.draw.rect(self.screen, grav_color, box_rect, 2, border_radius=5)
            self.screen.blit(grav_surf, grav_rect)

        # Music indicator
        if hasattr(self.sound, 'music'):
            music_status = "♪" if self.sound.music.enabled else "♪̶"
            music_surf = self.small_font.render(music_status, True, (100, 100, 100) if not self.sound.music.enabled else COLOR_SPB_YELLOW)
            self.screen.blit(music_surf, (SCREEN_WIDTH - 40, SCREEN_HEIGHT - 30))

        if self.state == "DEMO":
            demo_surf = self.font.render("DEMO (ESC för meny)", True, COLOR_SPB_YELLOW)
            rect = demo_surf.get_rect(topright=(SCREEN_WIDTH - 20, 55))
            self.screen.blit(demo_surf, rect)

    def _draw_minimap(self):
        """Draw a mini-map showing upcoming obstacles and collectibles."""
        # Mini-map dimensions and position
        map_width = 180
        map_height = 60
        map_x = SCREEN_WIDTH - map_width - 15
        map_y = 15

        # Scale factors (show next ~600 pixels of game world)
        view_distance = 600
        scale_x = map_width / view_distance
        scale_y = map_height / SCREEN_HEIGHT

        # Draw background
        map_surface = pygame.Surface((map_width, map_height), pygame.SRCALPHA)
        map_surface.fill((20, 20, 30, 200))

        # Draw ship position indicator
        ship_map_x = 10
        ship_map_y = int((self.ship.y + self.ship.height / 2) * scale_y)
        pygame.draw.polygon(map_surface, COLOR_SPB_WHITE,
                          [(ship_map_x, ship_map_y),
                           (ship_map_x - 4, ship_map_y - 3),
                           (ship_map_x - 4, ship_map_y + 3)])

        # Draw obstacles
        for obs in self.obstacles:
            rel_x = obs.x - self.ship.x
            if 0 < rel_x < view_distance:
                obs_map_x = int(rel_x * scale_x) + 15
                gap_top = int(obs.gap_y * scale_y)
                gap_bottom = int((obs.gap_y + GAP_SIZE) * scale_y)

                # Top obstacle
                pygame.draw.rect(map_surface, COLOR_SPB_RED,
                               (obs_map_x, 0, 3, gap_top))
                # Bottom obstacle
                pygame.draw.rect(map_surface, COLOR_SPB_RED,
                               (obs_map_x, gap_bottom, 3, map_height - gap_bottom))

        # Draw gravity zones
        for zone in self.gravity_zones:
            rel_x = zone.x - self.ship.x
            if -zone.width < rel_x < view_distance:
                zone_map_x = max(15, int(rel_x * scale_x) + 15)
                zone_map_width = int(zone.width * scale_x)
                zone_color = (*zone.color[:3], 80)
                pygame.draw.rect(map_surface, zone_color,
                               (zone_map_x, 0, zone_map_width, map_height))

        # Draw collectibles
        for col in self.collectibles:
            if not col.collected:
                rel_x = col.x - self.ship.x
                if 0 < rel_x < view_distance:
                    col_map_x = int(rel_x * scale_x) + 15
                    col_map_y = int(col.y * scale_y)
                    pygame.draw.circle(map_surface, col.color,
                                     (col_map_x, col_map_y), 3)

        # Draw border
        pygame.draw.rect(map_surface, (60, 60, 80), (0, 0, map_width, map_height), 1)

        # Label
        label = self.tiny_font.render("RADAR", True, (80, 80, 100))
        map_surface.blit(label, (map_width - 35, map_height - 14))

        self.screen.blit(map_surface, (map_x, map_y))

    def _draw_menu(self):
        # Logo area - SPB branding
        title1 = self.title_font.render("SCIENCE PARK", True, COLOR_SPB_WHITE)
        title2 = self.title_font.render("BORÅS", True, COLOR_SPB_YELLOW)
        self.screen.blit(title1, title1.get_rect(center=(SCREEN_WIDTH // 2, 150)))
        self.screen.blit(title2, title2.get_rect(center=(SCREEN_WIDTH // 2, 200)))

        # Tagline
        tagline = self.small_font.render("En bättre värld genom hållbara innovationer", True, COLOR_SPB_RED)
        self.screen.blit(tagline, tagline.get_rect(center=(SCREEN_WIDTH // 2, 250)))

        # Game title
        game_title = self.font.render("INNOVATION FLYER", True, COLOR_SPB_WHITE)
        self.screen.blit(game_title, game_title.get_rect(center=(SCREEN_WIDTH // 2, 320)))

        # Instructions
        self.draw_text_centered("Tryck MELLANSLAG för att starta", self.font, COLOR_SPB_YELLOW, 60)
        self.draw_text_centered("D = Demo   H = Topplista   M = Ljud   N = Musik", self.small_font, (150, 150, 150), 110)

        # Controls
        self.draw_text_centered("Kontroller: MELLANSLAG eller PIL UPP", self.small_font, (100, 100, 100), 160)

        # Draw preview ship
        preview_ship = InnovationShip()
        preview_ship.x = SCREEN_WIDTH // 2 - 22
        preview_ship.y = SCREEN_HEIGHT - 150
        preview_ship.draw(self.screen, True)

        # Draw some collectibles as decoration
        for i, ctype in enumerate(['recycle', 'leaf', 'lightbulb', 'circular', 'tech']):
            col = Collectible(100 + i * 110, SCREEN_HEIGHT - 80)
            col.type = ctype
            col.color = Collectible.TYPE_COLORS[ctype]
            col.draw(self.screen)

    def _draw_gameover(self):
        # Game over panel
        panel_rect = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 150, 400, 300)
        pygame.draw.rect(self.screen, (40, 39, 50), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, COLOR_SPB_RED, panel_rect, 3, border_radius=15)

        self.draw_text_centered("INNOVATION STOPPAD!", self.font, COLOR_SPB_RED, -100)
        self.draw_text_centered(f"Poäng: {self.score}", self.font, COLOR_SPB_WHITE, -50)
        self.draw_text_centered(f"Insamlade: {self.collected_items}   Max combo: x{self.max_combo}", self.small_font, COLOR_SPB_YELLOW, -5)
        self.draw_text_centered(f"Rekord: {self.highscores.get_top_score()}", self.small_font, (150, 150, 150), 30)
        self.draw_text_centered("Tryck MELLANSLAG för meny", self.small_font, (120, 120, 120), 100)

    def _draw_name_input(self):
        panel_rect = pygame.Rect(SCREEN_WIDTH // 2 - 220, SCREEN_HEIGHT // 2 - 160, 440, 320)
        pygame.draw.rect(self.screen, (40, 39, 50), panel_rect, border_radius=15)
        pygame.draw.rect(self.screen, COLOR_SPB_YELLOW, panel_rect, 3, border_radius=15)

        self.draw_text_centered("NY TOPPLISTA!", self.title_font, COLOR_SPB_YELLOW, -120)
        self.draw_text_centered(f"Poäng: {self.score}", self.font, COLOR_SPB_WHITE, -60)

        self.draw_text_centered("Ange ditt namn:", self.small_font, (180, 180, 180), 0)

        # Input box
        box_w, box_h = 300, 50
        box_x = (SCREEN_WIDTH - box_w) // 2
        box_y = SCREEN_HEIGHT // 2 + 40

        pygame.draw.rect(self.screen, (60, 59, 70), (box_x, box_y, box_w, box_h), border_radius=8)
        pygame.draw.rect(self.screen, COLOR_SPB_YELLOW, (box_x, box_y, box_w, box_h), 2, border_radius=8)

        cursor = "_" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
        name_surf = self.font.render(self.player_name + cursor, True, COLOR_SPB_WHITE)
        name_rect = name_surf.get_rect(center=(SCREEN_WIDTH // 2, box_y + box_h // 2))
        self.screen.blit(name_surf, name_rect)

        self.draw_text_centered("ENTER = Bekräfta   ESC = Hoppa över", self.tiny_font, (100, 100, 100), 120)

    def _draw_highscores(self):
        # Header
        title = self.title_font.render("TOPPINNOVATÖRER", True, COLOR_SPB_YELLOW)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 80)))

        scores = self.highscores.get_scores()

        if not scores:
            self.draw_text_centered("Inga poäng ännu!", self.font, (150, 150, 150), 0)
        else:
            y_start = 150
            for i, entry in enumerate(scores[:10]):
                if i == 0:
                    color = COLOR_SPB_YELLOW
                elif i < 3:
                    color = COLOR_SPB_WHITE
                else:
                    color = (150, 150, 150)

                rank = self.font.render(f"{i + 1}.", True, color)
                name = self.font.render(entry['name'][:15], True, color)
                score = self.font.render(str(entry['score']), True, color)

                self.screen.blit(rank, (SCREEN_WIDTH // 2 - 180, y_start + i * 40))
                self.screen.blit(name, (SCREEN_WIDTH // 2 - 130, y_start + i * 40))
                score_rect = score.get_rect(right=SCREEN_WIDTH // 2 + 180)
                score_rect.y = y_start + i * 40
                self.screen.blit(score, score_rect)

        back_text = self.small_font.render("Tryck MELLANSLAG eller ESC för att gå tillbaka", True, (100, 100, 100))
        self.screen.blit(back_text, back_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)))

    def run(self):
        while True:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    game = Game()
    game.run()
