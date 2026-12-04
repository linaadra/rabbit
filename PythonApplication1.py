import asyncio
import pygame
import random
import math
import hashlib
import hmac
import json
import os
import platform
import secrets
import sys
from pathlib import Path
from pygame import mixer

pygame.init()
LOGICAL_SIZE = (800, 450)
WINDOW_SIZE = (1000, 563)
display = pygame.display.set_mode(WINDOW_SIZE)
screen = pygame.Surface(LOGICAL_SIZE)
clock = pygame.time.Clock()
SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_size()
FOX_WIDTH = 64
FOX_HEIGHT = 64
RABBIT_WIDTH = 64
RABBIT_HEIGHT = 64
ROCK_GRAVITY = 900
RABBIT_GRAVITY = 1400
RABBIT_JUMP_SPEED = 900
RABBIT_HOP_SPEED = 50
FOX_GRAVITY = 1400
FOX_FIRST_JUMP_SPEED = 790
FOX_DOUBLE_JUMP_SPEED = 610
ROCK_SPEED = 800
ROCK_FIRE_INTERVAL = 240
INFINITY_ROCK_FIRE_INTERVAL = 1000
MAX_COMBO_STREAK = 5
COMBO_WINDOW_MS = 3500
MAX_RABBIT_COUNT = 20
background = pygame.transform.smoothscale(
    pygame.image.load('den_bck.png.jpeg').convert(), screen.get_size()
)
mixer.music.load('background.wav')
mixer.music.play(-1)
pygame.display.set_caption("Fox vs Rabbits")
icon = pygame.image.load('angry (1).png').convert_alpha()
pygame.display.set_icon(icon)
player_source = pygame.image.load('angry.png').convert_alpha()
player_color = pygame.transform.average_color(
    player_source, player_source.get_bounding_rect()
)
if max(player_color[:3]) < 32:
    player_mask = pygame.mask.from_surface(player_source)
    player_source = player_mask.to_surface(
        setcolor=(70, 220, 255), unsetcolor=(0, 0, 0, 0)
    )
plyerImg = pygame.transform.smoothscale(player_source, (64, 64))
stone_source = pygame.image.load('stone.png').convert_alpha()
stoneImg = pygame.transform.smoothscale(
    stone_source.subsurface(stone_source.get_bounding_rect()), (24, 32)
)
carrot_source = pygame.image.load('carrot.png').convert_alpha()
carrotImg = pygame.transform.smoothscale(
    carrot_source.subsurface(carrot_source.get_bounding_rect()), (16, 32)
)
stone_sound = mixer.Sound("laser.wav")
explosion_sound = mixer.Sound("explosion.wav")
font = pygame.font.Font("freesansbold.ttf", 32)
high_font = pygame.font.Font("freesansbold.ttf", 32)
over_font = pygame.font.Font("freesansbold.ttf", 64)
small_font = pygame.font.Font("freesansbold.ttf", 24)
tiny_font = pygame.font.Font("freesansbold.ttf", 16)

# Game states
STATE_HOME = 0
STATE_LEVEL = 1
STATE_LEVEL_COMPLETE = 2
STATE_GAME_OVER = 3
STATE_INFINITY = 4
STATE_LEVEL_SELECT = 5
STATE_AUTH = 6
STATE_LEADERBOARD = 7
LEVELS_BUTTON_RECT = pygame.Rect(170, 155, 210, 60)
INFINITY_BUTTON_RECT = pygame.Rect(420, 155, 210, 60)
ACCOUNT_BUTTON_RECT = pygame.Rect(170, 245, 460, 56)
LEADERBOARD_BUTTON_RECT = pygame.Rect(170, 320, 460, 56)
LEVEL_SELECT_RECTS = [
    pygame.Rect(32 + column * 148, 112 + row * 108, 132, 90)
    for row in range(2)
    for column in range(5)
]
BACK_BUTTON_RECT = pygame.Rect(300, 355, 200, 50)
LEVEL_PAGE_PREV_RECT = pygame.Rect(80, 355, 190, 50)
LEVEL_PAGE_NEXT_RECT = pygame.Rect(530, 355, 190, 50)
AUTH_SIGNIN_RECT = pygame.Rect(150, 78, 240, 48)
AUTH_CREATE_RECT = pygame.Rect(410, 78, 240, 48)
AUTH_NAME_RECT = pygame.Rect(230, 160, 420, 48)
AUTH_PASSWORD_RECT = pygame.Rect(230, 230, 420, 48)
AUTH_SUBMIT_RECT = pygame.Rect(300, 310, 200, 50)
AUTH_BACK_RECT = pygame.Rect(300, 375, 200, 45)
RESTART_BUTTON_RECT = pygame.Rect(70, 315, 200, 60)
NEXT_BUTTON_RECT = pygame.Rect(300, 315, 200, 60)
LEVEL_COMPLETE_HOME_BUTTON_RECT = pygame.Rect(530, 315, 200, 60)
RESTART_GAME_BUTTON_RECT = pygame.Rect(200, 255, 200, 60)
HOME_BUTTON_RECT = pygame.Rect(420, 255, 200, 60)

BROWSER_WINDOW = getattr(platform, "window", None)
IS_WEB = (
    BROWSER_WINDOW is not None
    or sys.platform in ("emscripten", "wasi")
)
BROWSER_STORAGE = (
    getattr(BROWSER_WINDOW, "localStorage", None)
    if BROWSER_WINDOW is not None else None
)
LOCAL_APP_DATA = os.environ.get("LOCALAPPDATA")
if IS_WEB:
    PROFILE_DIRECTORY = Path(".")
elif LOCAL_APP_DATA:
    PROFILE_DIRECTORY = Path(LOCAL_APP_DATA) / "FoxVsRabbits"
else:
    PROFILE_DIRECTORY = Path.home() / ".fox_vs_rabbits"
PROFILE_FILE = PROFILE_DIRECTORY / "profiles.json"
PROFILE_STORAGE_KEY = "fox-vs-rabbits.profiles.v1"

game_state = STATE_HOME
last_game_mode = STATE_LEVEL
pending_game_mode = None
level = 1
max_level = 50
score_value = 0
high_score = 0
infinity_mode = False
infinity_started_at = 0
infinity_last_spawn = 0
user_profiles = {}
profile_store_error = None
current_user_key = None
auth_name = ""
auth_password = ""
auth_active_field = "name"
auth_create_mode = False
auth_message = ""
throws_this_level = 0
level_rabbit_target = 4
current_level_stars = 0
level_select_page = 0
level_challenge = "Standard wave"
combo_streak = 0
combo_last_kill_at = 0
combo_burst_ready = False
fox_has_shield = False
rapid_fire_until = 0
pickups = []

next_carrot_attack_at = 0
carrot_bullets = []
rock_projectiles = []
power_rock_charges = 0
next_rock_fire_at = 0
space_held = False

# Player
playerX = 40
playerY = SCREEN_HEIGHT - FOX_HEIGHT
playerY_velocity = 0
jumps_remaining = 2
jump_key_down = False

# Enemy management
enemyImg = pygame.transform.smoothscale(icon, (64, 64))


def make_rabbit_variant(tint):
    variant = enemyImg.copy()
    variant.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return variant


RABBIT_IMAGES = {
    "normal": enemyImg,
    "swift": make_rabbit_variant((70, 180, 255)),
    "armored": make_rabbit_variant((210, 170, 80)),
    "thrower": make_rabbit_variant((110, 220, 100)),
    "boss": make_rabbit_variant((210, 70, 100))
}


def choose_rabbit_type(index, level_number=None, elapsed=0):
    if level_number is None:
        available_types = ["normal"]
        if elapsed >= 12:
            available_types.append("swift")
        if elapsed >= 28:
            available_types.append("armored")
        if elapsed >= 45:
            available_types.append("thrower")
    else:
        available_types = ["normal"]
        if level_number >= 3:
            available_types.append("swift")
        if level_number >= 5:
            available_types.append("armored")
        if level_number >= 8:
            available_types.append("thrower")
        if level_number % 4 == 0:
            return "swift"
        if level_number % 3 == 0 and index % 2 == 0:
            return "armored"
    return random.choice(available_types)


def create_rabbit(row, slot, respawns=0, spawn_x=650, rabbit_type=None, hp=None):
    spawn_offset = row * 160
    if rabbit_type is None:
        if game_state == STATE_INFINITY:
            elapsed = (pygame.time.get_ticks() - infinity_started_at) / 1000
            rabbit_type = choose_rabbit_type(slot, elapsed=elapsed)
        else:
            rabbit_type = choose_rabbit_type(slot, level_number=level)
    is_boss = rabbit_type == "boss"
    rabbit_width = 92 if is_boss else RABBIT_WIDTH
    rabbit_height = 92 if is_boss else RABBIT_HEIGHT
    health = hp if hp is not None else (2 if rabbit_type == "armored" else 1)
    if is_boss and hp is None:
        health = 6 + max(1, level // 5)
    if rabbit_type == "swift":
        hop_speed = 105
        jump_speed = 980
        hop_delay = (200, 400)
    elif rabbit_type == "boss":
        hop_speed = 24
        jump_speed = 650
        hop_delay = (700, 1100)
    else:
        hop_speed = RABBIT_HOP_SPEED
        jump_speed = RABBIT_JUMP_SPEED
        hop_delay = (250, 500)
    return {
        'x': spawn_x + spawn_offset + slot * 80,
        'y': SCREEN_HEIGHT - rabbit_height,
        'base_y': SCREEN_HEIGHT - rabbit_height,
        'vy': 0,
        'vx': 0,
        'jumping': False,
        'next_jump_at': pygame.time.get_ticks() + random.randint(0, 1200),
        'alive': True,
        'respawns_left': respawns,
        'row': row,
        'slot': slot,
        'type': rabbit_type,
        'hp': health,
        'max_hp': health,
        'width': rabbit_width,
        'height': rabbit_height,
        'next_throw_at': pygame.time.get_ticks() + random.randint(1800, 3600),
        'hop_speed': hop_speed,
        'jump_speed': jump_speed,
        'hop_delay': hop_delay
    }

def create_enemies(num, respawns=0, first_row=0, spawn_x=650, elapsed=0):
    if game_state == STATE_INFINITY and elapsed == 0:
        elapsed = (pygame.time.get_ticks() - infinity_started_at) / 1000
    return [
        create_rabbit(
            first_row + index // 2, index % 2, respawns, spawn_x,
            choose_rabbit_type(
                index,
                elapsed=elapsed if game_state == STATE_INFINITY else 0,
                level_number=None if game_state == STATE_INFINITY else level
            )
        )
        for index in range(num)
    ]

enemies = []
level_respawns = 0


def load_profiles():
    global user_profiles, profile_store_error
    try:
        if IS_WEB:
            if BROWSER_STORAGE is None:
                raise RuntimeError("Browser storage is unavailable.")
            saved_profiles = BROWSER_STORAGE.getItem(PROFILE_STORAGE_KEY)
            if saved_profiles is None:
                return
            saved_profiles = str(saved_profiles)
        else:
            if not PROFILE_FILE.exists():
                return
            saved_profiles = PROFILE_FILE.read_text(encoding="utf-8")
        saved_data = json.loads(saved_profiles)
        if not isinstance(saved_data, dict) or not isinstance(
            saved_data.get("users"), dict
        ):
            raise ValueError("The save file has an invalid format.")
        for key, profile in saved_data["users"].items():
            if (
                not isinstance(key, str)
                or not isinstance(profile, dict)
                or not isinstance(profile.get("name"), str)
                or not isinstance(profile.get("salt"), str)
                or not isinstance(profile.get("password_hash"), str)
                or not isinstance(profile.get("unlocked_level"), int)
                or not isinstance(profile.get("last_level"), int)
                or not isinstance(profile.get("level_stars"), dict)
                or not isinstance(profile.get("infinity_best"), int)
            ):
                raise ValueError("A saved profile has an invalid format.")
            if (
                key != profile["name"].casefold()
                or not 1 <= profile["unlocked_level"] <= max_level
                or not 1 <= profile["last_level"] <= max_level
                or profile["infinity_best"] < 0
            ):
                raise ValueError("A saved profile has invalid progress values.")
            try:
                salt = bytes.fromhex(profile["salt"])
                password_hash = bytes.fromhex(profile["password_hash"])
            except ValueError as error:
                raise ValueError("A saved profile has invalid password data.") from error
            if len(salt) != 16 or len(password_hash) != 32:
                raise ValueError("A saved profile has invalid password data.")
            for saved_level, stars in profile["level_stars"].items():
                if (
                    not saved_level.isdigit()
                    or not 1 <= int(saved_level) <= max_level
                    or not isinstance(stars, int)
                    or not 0 <= stars <= 3
                ):
                    raise ValueError("A saved profile has invalid star ratings.")
        user_profiles = saved_data["users"]
    except (OSError, RuntimeError, TypeError, json.JSONDecodeError, ValueError) as error:
        profile_store_error = "Could not load saved profiles: " + str(error)


def save_profiles():
    global profile_store_error
    try:
        serialized_profiles = json.dumps({"users": user_profiles}, indent=2)
        if IS_WEB:
            if BROWSER_STORAGE is None:
                raise RuntimeError("Browser storage is unavailable.")
            BROWSER_STORAGE.setItem(PROFILE_STORAGE_KEY, serialized_profiles)
        else:
            PROFILE_DIRECTORY.mkdir(parents=True, exist_ok=True)
            temporary_file = PROFILE_FILE.with_suffix(".tmp")
            temporary_file.write_text(serialized_profiles, encoding="utf-8")
            os.replace(temporary_file, PROFILE_FILE)
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        profile_store_error = "Could not save profiles: " + str(error)
        return False
    profile_store_error = None
    return True


def password_digest(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 200000
    )


load_profiles()


def show_score(x, y):
    score = font.render("Rabbits: " + str(score_value), True, (255, 255, 255))
    screen.blit(score, (x, y))

def show_high_score():
    high_text = high_font.render("High Score : " + str(high_score), True, (255, 255, 255))
    screen.blit(high_text, (500, 10))

def show_power_rocks():
    power_text = font.render(
        "Power Rocks: " + str(power_rock_charges), True, (255, 220, 80)
    )
    screen.blit(power_text, (10, 48))


def show_combat_status(now):
    if combo_burst_ready:
        combo_label = "Combo ready! Press X for a triple-rock burst"
        combo_color = (255, 220, 80)
    else:
        combo_label = "Combo: " + str(combo_streak) + "/" + str(MAX_COMBO_STREAK)
        combo_color = (255, 255, 255)
    combo_text = tiny_font.render(combo_label, True, combo_color)
    screen.blit(combo_text, (10, 82))
    if fox_has_shield:
        shield_text = tiny_font.render("Foxleaf shield ready", True, (120, 255, 150))
        screen.blit(shield_text, (10, 102))
    elif now < rapid_fire_until:
        rapid_text = tiny_font.render("Swift paws: faster rocks!", True, (140, 220, 255))
        screen.blit(rapid_text, (10, 102))


def show_level(x, y):
    level_text = font.render("Level : " + str(level), True, (255, 255, 0))
    screen.blit(level_text, (x, y))

def game_over_text():
    over_text = over_font.render("GAME OVER", True, (255, 255, 255))
    screen.blit(over_text, (200, 165))

def level_complete_text():
    title = "ALL LEVELS COMPLETE!" if level == max_level else "LEVEL COMPLETE"
    complete_text = high_font.render(title, True, (0, 255, 0))
    screen.blit(complete_text, complete_text.get_rect(center=(400, 145)))
    stars_text = font.render(
        "This run: " + str(current_level_stars) + "/3 stars",
        True, (255, 220, 80)
    )
    screen.blit(stars_text, stars_text.get_rect(center=(400, 210)))

def you_win_text():
    win_text = over_font.render("YOU WIN!", True, (0, 255, 0))
    screen.blit(win_text, (200, 165))

def home_screen():
    title = over_font.render("FOX VS RABBITS", True, (255, 255, 255))
    screen.blit(title, title.get_rect(center=(400, 68)))
    pygame.draw.rect(screen, (0, 128, 255), LEVELS_BUTTON_RECT)
    pygame.draw.rect(screen, (0, 128, 255), INFINITY_BUTTON_RECT)
    account_color = (0, 128, 255)
    if current_user_key is not None:
        account_color = (120, 80, 180)
    pygame.draw.rect(screen, account_color, ACCOUNT_BUTTON_RECT)
    pygame.draw.rect(screen, (0, 128, 255), LEADERBOARD_BUTTON_RECT)
    levels_text = font.render("Levels", True, (255, 255, 255))
    inf_text = font.render("Infinity", True, (255, 255, 255))
    if current_user_key is None:
        account_label = "Sign In / Create Account"
    else:
        account_label = "Signed in: " + user_profiles[current_user_key]["name"]
        account_label += " (Sign Out)"
    account_text = small_font.render(account_label, True, (255, 255, 255))
    leaderboard_text = font.render("Leaderboard", True, (255, 255, 255))
    screen.blit(levels_text, levels_text.get_rect(center=LEVELS_BUTTON_RECT.center))
    screen.blit(inf_text, inf_text.get_rect(center=INFINITY_BUTTON_RECT.center))
    screen.blit(account_text, account_text.get_rect(center=ACCOUNT_BUTTON_RECT.center))
    screen.blit(
        leaderboard_text,
        leaderboard_text.get_rect(center=LEADERBOARD_BUTTON_RECT.center)
    )
    controls_text = small_font.render(
        "UP: Jump  |  SPACE: Throw  |  X: Combo burst",
        True, (255, 255, 255)
    )
    screen.blit(controls_text, controls_text.get_rect(center=(400, 410)))
    pickup_hint = tiny_font.render(
        "Pickups: shield  |  swift paws  |  heavy stones",
        True, (225, 235, 225)
    )
    screen.blit(pickup_hint, pickup_hint.get_rect(center=(400, 433)))


def auth_screen():
    title = high_font.render("Account", True, (255, 255, 255))
    screen.blit(title, title.get_rect(center=(400, 38)))
    pygame.draw.rect(
        screen, (0, 150, 100) if not auth_create_mode else (70, 70, 90),
        AUTH_SIGNIN_RECT
    )
    pygame.draw.rect(
        screen, (0, 150, 100) if auth_create_mode else (70, 70, 90),
        AUTH_CREATE_RECT
    )
    signin_text = small_font.render("Sign In", True, (255, 255, 255))
    create_text = small_font.render("Create Account", True, (255, 255, 255))
    screen.blit(signin_text, signin_text.get_rect(center=AUTH_SIGNIN_RECT.center))
    screen.blit(create_text, create_text.get_rect(center=AUTH_CREATE_RECT.center))

    name_label = small_font.render("Name", True, (255, 255, 255))
    password_label = small_font.render("Password", True, (255, 255, 255))
    screen.blit(name_label, (AUTH_NAME_RECT.x - 100, AUTH_NAME_RECT.y + 10))
    screen.blit(password_label, (AUTH_PASSWORD_RECT.x - 115, AUTH_PASSWORD_RECT.y + 10))
    name_color = (255, 220, 80) if auth_active_field == "name" else (255, 255, 255)
    password_color = (
        (255, 220, 80) if auth_active_field == "password" else (255, 255, 255)
    )
    pygame.draw.rect(screen, (35, 35, 45), AUTH_NAME_RECT)
    pygame.draw.rect(screen, (35, 35, 45), AUTH_PASSWORD_RECT)
    pygame.draw.rect(screen, name_color, AUTH_NAME_RECT, 2)
    pygame.draw.rect(screen, password_color, AUTH_PASSWORD_RECT, 2)
    name_text = small_font.render(auth_name, True, (255, 255, 255))
    password_text = small_font.render("*" * len(auth_password), True, (255, 255, 255))
    screen.blit(name_text, (AUTH_NAME_RECT.x + 10, AUTH_NAME_RECT.y + 10))
    screen.blit(password_text, (AUTH_PASSWORD_RECT.x + 10, AUTH_PASSWORD_RECT.y + 10))

    if auth_message:
        message = tiny_font.render(auth_message, True, (255, 170, 120))
        screen.blit(message, message.get_rect(center=(400, 292)))
    submit_label = "Create Account" if auth_create_mode else "Sign In"
    pygame.draw.rect(screen, (0, 128, 255), AUTH_SUBMIT_RECT)
    submit_text = small_font.render(submit_label, True, (255, 255, 255))
    screen.blit(submit_text, submit_text.get_rect(center=AUTH_SUBMIT_RECT.center))
    pygame.draw.rect(screen, (128, 0, 255), AUTH_BACK_RECT)
    back_text = small_font.render("Back", True, (255, 255, 255))
    screen.blit(back_text, back_text.get_rect(center=AUTH_BACK_RECT.center))


def level_select_screen():
    title = over_font.render("Choose a Level", True, (255, 255, 255))
    screen.blit(title, title.get_rect(center=(400, 43)))
    profile = user_profiles[current_user_key]
    saved_level = profile["last_level"]
    first_level = level_select_page * len(LEVEL_SELECT_RECTS) + 1
    progress = small_font.render(
        "Levels " + str(first_level) + "-"
        + str(min(first_level + len(LEVEL_SELECT_RECTS) - 1, max_level))
        + "  |  Unlocked through " + str(profile["unlocked_level"])
        + "  |  Continue at " + str(saved_level),
        True, (255, 255, 255)
    )
    screen.blit(progress, progress.get_rect(center=(400, 83)))

    for level_number, button_rect in enumerate(
        LEVEL_SELECT_RECTS, start=first_level
    ):
        if level_number > max_level:
            break
        unlocked = level_number <= profile["unlocked_level"]
        color = (0, 115, 90) if unlocked else (65, 65, 75)
        pygame.draw.rect(screen, color, button_rect)
        pygame.draw.rect(screen, (220, 220, 220), button_rect, 2)
        if unlocked:
            label = small_font.render(
                "Level " + str(level_number), True, (255, 255, 255)
            )
            stars = profile["level_stars"].get(str(level_number), 0)
            star_label = small_font.render(
                "Stars: " + str(stars) + "/3", True, (255, 220, 80)
            )
            screen.blit(label, label.get_rect(center=(button_rect.centerx, button_rect.y + 30)))
            screen.blit(star_label, star_label.get_rect(center=(button_rect.centerx, button_rect.y + 65)))
        else:
            lock_x = button_rect.right - 32
            pygame.draw.arc(
                screen, (235, 235, 235),
                pygame.Rect(lock_x + 5, button_rect.y + 12, 18, 22),
                0, math.pi, 3
            )
            pygame.draw.rect(
                screen, (235, 235, 235),
                pygame.Rect(lock_x + 2, button_rect.y + 24, 24, 20)
            )
            pygame.draw.circle(
                screen, (65, 65, 75), (lock_x + 14, button_rect.y + 32), 2
            )
            locked_text = small_font.render("Locked", True, (220, 220, 220))
            screen.blit(
                locked_text,
                locked_text.get_rect(center=(button_rect.centerx - 5, button_rect.y + 67))
            )

    if level_select_page > 0:
        pygame.draw.rect(screen, (0, 128, 255), LEVEL_PAGE_PREV_RECT)
        previous_text = small_font.render("Previous", True, (255, 255, 255))
        screen.blit(
            previous_text, previous_text.get_rect(center=LEVEL_PAGE_PREV_RECT.center)
        )
    if first_level + len(LEVEL_SELECT_RECTS) <= max_level:
        pygame.draw.rect(screen, (0, 128, 255), LEVEL_PAGE_NEXT_RECT)
        next_text = small_font.render("More Levels", True, (255, 255, 255))
        screen.blit(
            next_text, next_text.get_rect(center=LEVEL_PAGE_NEXT_RECT.center)
        )
    pygame.draw.rect(screen, (128, 0, 255), BACK_BUTTON_RECT)
    back_text = small_font.render("Back", True, (255, 255, 255))
    screen.blit(back_text, back_text.get_rect(center=BACK_BUTTON_RECT.center))


def leaderboard_screen():
    title = over_font.render("Infinity Leaderboard", True, (255, 255, 255))
    screen.blit(title, title.get_rect(center=(400, 48)))
    ranked_profiles = sorted(
        (
            profile for profile in user_profiles.values()
            if profile["infinity_best"] > 0
        ),
        key=lambda profile: (-profile["infinity_best"], profile["name"].casefold())
    )[:10]
    if not ranked_profiles:
        empty_text = font.render("No infinity scores yet.", True, (255, 255, 255))
        screen.blit(empty_text, empty_text.get_rect(center=(400, 180)))
    else:
        screen.blit(tiny_font.render("Player", True, (255, 255, 255)), (105, 91))
        screen.blit(tiny_font.render("High Score", True, (255, 255, 255)), (410, 91))
        screen.blit(tiny_font.render("Level Stars", True, (255, 255, 255)), (570, 91))
        row_background = pygame.Surface((640, 22), pygame.SRCALPHA)
        pygame.draw.rect(
            row_background, (24, 31, 42, 150), row_background.get_rect(),
            border_radius=5
        )
        for rank, profile in enumerate(ranked_profiles, start=1):
            name_text = tiny_font.render(
                str(rank) + ".  " + profile["name"], True, (255, 255, 255)
            )
            score_text = tiny_font.render(
                str(profile["infinity_best"]),
                True, (255, 220, 80)
            )
            star_total = sum(profile["level_stars"].values())
            stars_text = tiny_font.render(
                str(star_total) + "/150", True, (255, 220, 80)
            )
            y = 94 + rank * 22
            screen.blit(row_background, (80, y - 2))
            screen.blit(name_text, (105, y))
            screen.blit(score_text, (410, y))
            screen.blit(stars_text, (590, y))

    pygame.draw.rect(screen, (128, 0, 255), BACK_BUTTON_RECT)
    back_text = small_font.render("Back", True, (255, 255, 255))
    screen.blit(back_text, back_text.get_rect(center=BACK_BUTTON_RECT.center))

def draw_restart_button():
    pygame.draw.rect(screen, (0, 128, 255), RESTART_BUTTON_RECT)
    button_text = font.render("Restart", True, (255, 255, 255))
    text_rect = button_text.get_rect(center=RESTART_BUTTON_RECT.center)
    screen.blit(button_text, text_rect)
    return RESTART_BUTTON_RECT

def draw_next_button():
    pygame.draw.rect(screen, (0, 200, 100), NEXT_BUTTON_RECT)
    label = "Next Level" if level < max_level else "Level Select"
    button_text = font.render(label, True, (255, 255, 255))
    text_rect = button_text.get_rect(center=NEXT_BUTTON_RECT.center)
    screen.blit(button_text, text_rect)
    return NEXT_BUTTON_RECT

def draw_level_complete_home_button():
    pygame.draw.rect(screen, (128, 0, 255), LEVEL_COMPLETE_HOME_BUTTON_RECT)
    button_text = font.render("Home", True, (255, 255, 255))
    text_rect = button_text.get_rect(center=LEVEL_COMPLETE_HOME_BUTTON_RECT.center)
    screen.blit(button_text, text_rect)
    return LEVEL_COMPLETE_HOME_BUTTON_RECT

def draw_restart_level_button():
    pygame.draw.rect(screen, (0, 128, 255), RESTART_GAME_BUTTON_RECT)
    button_text = font.render("Restart", True, (255, 255, 255))
    text_rect = button_text.get_rect(center=RESTART_GAME_BUTTON_RECT.center)
    screen.blit(button_text, text_rect)
    return RESTART_GAME_BUTTON_RECT

def draw_home_button():
    pygame.draw.rect(screen, (128, 0, 255), HOME_BUTTON_RECT)
    button_text = font.render("Home", True, (255, 255, 255))
    text_rect = button_text.get_rect(center=HOME_BUTTON_RECT.center)
    screen.blit(button_text, text_rect)
    return HOME_BUTTON_RECT

def player(x, y):
    screen.blit(plyerImg, (x, y))

def enemy(rabbit):
    rabbit_image = RABBIT_IMAGES.get(rabbit["type"], enemyImg)
    scaled_image = rabbit_image
    if rabbit["width"] != RABBIT_WIDTH or rabbit["height"] != RABBIT_HEIGHT:
        scaled_image = pygame.transform.smoothscale(
            rabbit_image, (rabbit["width"], rabbit["height"])
        )
    screen.blit(scaled_image, (round(rabbit["x"]), round(rabbit["y"])))

    if rabbit["type"] == "swift":
        pygame.draw.line(
            screen, (170, 235, 255),
            (round(rabbit["x"] - 12), round(rabbit["y"] + 20)),
            (round(rabbit["x"] - 3), round(rabbit["y"] + 20)), 3
        )
        pygame.draw.line(
            screen, (170, 235, 255),
            (round(rabbit["x"] - 10), round(rabbit["y"] + 30)),
            (round(rabbit["x"] - 2), round(rabbit["y"] + 30)), 2
        )
    elif rabbit["type"] == "armored":
        pygame.draw.arc(
            screen, (255, 225, 130),
            pygame.Rect(
                round(rabbit["x"] + 10), round(rabbit["y"] + 3),
                rabbit["width"] - 20, rabbit["height"] - 8
            ),
            math.pi, math.tau, 4
        )
    elif rabbit["type"] == "thrower":
        pygame.draw.circle(
            screen, (255, 120, 70),
            (round(rabbit["x"] + rabbit["width"] - 10), round(rabbit["y"] + 18)),
            7
        )
    elif rabbit["type"] == "boss":
        pygame.draw.ellipse(
            screen, (255, 215, 70),
            pygame.Rect(
                round(rabbit["x"] - 4), round(rabbit["y"] - 4),
                rabbit["width"] + 8, rabbit["height"] + 8
            ), 3
        )

    if rabbit["max_hp"] > 1:
        bar_width = rabbit["width"]
        bar_y = round(rabbit["y"] - 10)
        pygame.draw.rect(
            screen, (60, 20, 20),
            pygame.Rect(round(rabbit["x"]), bar_y, bar_width, 6)
        )
        pygame.draw.rect(
            screen, (255, 90, 70),
            pygame.Rect(
                round(rabbit["x"]), bar_y,
                round(bar_width * rabbit["hp"] / rabbit["max_hp"]), 6
            )
        )

def fire_bullet(powered, angle_degrees):
    angle = math.radians(angle_degrees)
    return {
        'x': playerX + FOX_WIDTH - 8,
        'y': playerY + (FOX_HEIGHT - stoneImg.get_height()) / 2,
        'vx': ROCK_SPEED * math.cos(angle),
        'vy': -ROCK_SPEED * math.sin(angle),
        'powered': powered,
        'bounces_left': 3 if powered else 0
    }


def spawn_pickup(x, y, guaranteed=False):
    if not guaranteed and random.random() > 0.18:
        return
    pickups.append({
        'x': x,
        'y': y,
        'kind': random.choice(("shield", "rapid", "stone")),
        'created_at': pygame.time.get_ticks()
    })


def apply_pickup(pickup, now):
    global fox_has_shield, rapid_fire_until, power_rock_charges
    if pickup["kind"] == "shield":
        fox_has_shield = True
    elif pickup["kind"] == "rapid":
        rapid_fire_until = max(rapid_fire_until, now) + 8000
    else:
        power_rock_charges += 1


def draw_pickup(pickup):
    colors = {
        "shield": (80, 235, 130),
        "rapid": (80, 190, 255),
        "stone": (255, 210, 80)
    }
    labels = {"shield": "S", "rapid": ">", "stone": "+"}
    center = (round(pickup["x"]), round(pickup["y"]))
    pygame.draw.circle(screen, colors[pickup["kind"]], center, 13)
    pygame.draw.circle(screen, (255, 255, 255), center, 13, 2)
    label = tiny_font.render(labels[pickup["kind"]], True, (35, 35, 35))
    screen.blit(label, label.get_rect(center=center))
    name = {
        "shield": "Foxleaf",
        "rapid": "Swift paws",
        "stone": "Heavy stone"
    }[pickup["kind"]]
    name_text = tiny_font.render(name, True, (255, 255, 255))
    screen.blit(name_text, name_text.get_rect(midbottom=(center[0], center[1] - 14)))


def fire_combo_burst(now):
    global combo_streak, combo_last_kill_at, combo_burst_ready
    global next_rock_fire_at
    global throws_this_level
    if not combo_burst_ready:
        return
    for angle in (30, 45, 60):
        rock = fire_bullet(False, angle)
        if now < rapid_fire_until:
            rock["vx"] *= 1.35
            rock["vy"] *= 1.35
        rock_projectiles.append(rock)
    if game_state == STATE_LEVEL:
        throws_this_level += 3
    combo_streak = 0
    combo_last_kill_at = 0
    combo_burst_ready = False
    next_rock_fire_at = now + INFINITY_ROCK_FIRE_INTERVAL
    stone_sound.play()


def reset_player():
    global playerY, playerY_velocity, jumps_remaining, jump_key_down
    global space_held, next_rock_fire_at
    playerY = SCREEN_HEIGHT - FOX_HEIGHT
    playerY_velocity = 0
    jumps_remaining = 2
    jump_key_down = False
    space_held = False
    next_rock_fire_at = 0
    rock_projectiles.clear()

def setup_level(lvl):
    global enemies, level_respawns, next_carrot_attack_at
    global level_rabbit_target, throws_this_level, current_level_stars
    global level_challenge, combo_streak, combo_last_kill_at, combo_burst_ready
    global fox_has_shield, rapid_fire_until, pickups
    carrot_bullets.clear()
    if lvl == 1:
        rabbit_count = 4
    elif lvl == 2:
        rabbit_count = 6
    else:
        rabbit_count = min(
            MAX_RABBIT_COUNT, 6 + 2 * ((lvl - 3) // 4)
        )
    level_respawns = 1 if lvl >= 16 and lvl % 3 == 0 else 0
    enemies = create_enemies(rabbit_count, level_respawns)
    if lvl % 5 == 0:
        enemies.append(
            create_rabbit(
                row=0, slot=0, spawn_x=690, rabbit_type="boss",
                hp=6 + lvl // 5
            )
        )
        level_challenge = "Boss finale: defeat the giant rabbit!"
    elif lvl % 4 == 0:
        level_challenge = "Swift hops: rabbits move faster."
    elif lvl % 3 == 0:
        level_challenge = "Armored patrol: some rabbits need two hits."
    elif lvl >= 8:
        level_challenge = "Carrot throwers join the wave."
    else:
        level_challenge = "Watch their hops and aim your rocks."
    next_carrot_attack_at = (
        None if lvl == 1 else pygame.time.get_ticks() + 5000
    )
    level_rabbit_target = sum(
        rabbit["max_hp"] * (rabbit["respawns_left"] + 1)
        for rabbit in enemies
    )
    throws_this_level = 0
    current_level_stars = 0
    combo_streak = 0
    combo_last_kill_at = 0
    combo_burst_ready = False
    fox_has_shield = False
    rapid_fire_until = 0
    pickups = []
    rock_projectiles.clear()

def setup_infinity():
    global enemies, infinity_started_at, infinity_last_spawn
    global next_carrot_attack_at
    global combo_streak, combo_last_kill_at, combo_burst_ready
    global fox_has_shield, rapid_fire_until, pickups
    carrot_bullets.clear()
    rock_projectiles.clear()
    infinity_started_at = pygame.time.get_ticks()
    infinity_last_spawn = infinity_started_at
    enemies = create_enemies(6)
    next_carrot_attack_at = infinity_started_at + 10000
    combo_streak = 0
    combo_last_kill_at = 0
    combo_burst_ready = False
    fox_has_shield = False
    rapid_fire_until = 0
    pickups = []


def start_level_selection():
    global game_state, last_game_mode, score_value, power_rock_charges
    global level_select_page
    global high_score
    game_state = STATE_LEVEL_SELECT
    last_game_mode = STATE_LEVEL
    score_value = 0
    power_rock_charges = 0
    high_score = user_profiles[current_user_key]["infinity_best"]
    level_select_page = (
        user_profiles[current_user_key]["last_level"] - 1
    ) // len(LEVEL_SELECT_RECTS)


def start_selected_level(level_number):
    global game_state, level, score_value, power_rock_charges, high_score
    level = level_number
    score_value = 0
    power_rock_charges = 0
    high_score = user_profiles[current_user_key]["infinity_best"]
    user_profiles[current_user_key]["last_level"] = level
    save_profiles()
    setup_level(level)
    reset_player()
    game_state = STATE_LEVEL


def start_infinity_mode():
    global game_state, last_game_mode, score_value, power_rock_charges
    global high_score
    game_state = STATE_INFINITY
    last_game_mode = STATE_INFINITY
    score_value = 0
    power_rock_charges = 0
    high_score = user_profiles[current_user_key]["infinity_best"]
    setup_infinity()
    reset_player()


def start_after_authentication():
    global pending_game_mode, game_state
    requested_mode = pending_game_mode
    pending_game_mode = None
    if requested_mode == STATE_LEVEL_SELECT:
        start_level_selection()
    elif requested_mode == STATE_INFINITY:
        start_infinity_mode()
    else:
        game_state = STATE_HOME


def submit_authentication():
    global auth_message, auth_name, auth_password, current_user_key, high_score
    if profile_store_error:
        auth_message = profile_store_error
        return

    name = auth_name.strip()
    if not name:
        auth_message = "Enter your name."
        return
    if len(name) > 20:
        auth_message = "Names can be at most 20 characters."
        return
    key = name.casefold()
    profile = user_profiles.get(key)

    if auth_create_mode:
        if profile is not None:
            auth_message = "That name is already in use."
            return
        if len(auth_password) < 6:
            auth_message = "Use a password with at least 6 characters."
            return
        salt = secrets.token_bytes(16)
        user_profiles[key] = {
            "name": name,
            "salt": salt.hex(),
            "password_hash": password_digest(auth_password, salt).hex(),
            "unlocked_level": 1,
            "last_level": 1,
            "level_stars": {},
            "infinity_best": 0
        }
        if not save_profiles():
            del user_profiles[key]
            auth_message = profile_store_error
            return
    else:
        if profile is None:
            auth_message = "Name or password is incorrect."
            return
        try:
            salt = bytes.fromhex(profile["salt"])
            expected_hash = bytes.fromhex(profile["password_hash"])
        except ValueError:
            auth_message = "This saved account has invalid password data."
            return
        actual_hash = password_digest(auth_password, salt)
        if not hmac.compare_digest(actual_hash, expected_hash):
            auth_message = "Name or password is incorrect."
            return

    current_user_key = key
    high_score = user_profiles[key]["infinity_best"]
    auth_name = ""
    auth_password = ""
    auth_message = ""
    start_after_authentication()


def stars_for_throws(throws, rabbit_count):
    if throws <= rabbit_count * 1.25:
        return 3
    if throws <= rabbit_count * 1.75:
        return 2
    return 1


def complete_level():
    global current_level_stars, game_state
    current_level_stars = stars_for_throws(throws_this_level, level_rabbit_target)
    profile = user_profiles[current_user_key]
    level_key = str(level)
    profile["level_stars"][level_key] = max(
        current_level_stars, profile["level_stars"].get(level_key, 0)
    )
    profile["unlocked_level"] = min(
        max_level, max(profile["unlocked_level"], level + 1)
    )
    profile["last_level"] = min(level + 1, max_level)
    save_profiles()
    game_state = STATE_LEVEL_COMPLETE


def record_infinity_score():
    global high_score
    profile = user_profiles[current_user_key]
    if score_value > profile["infinity_best"]:
        profile["infinity_best"] = score_value
        high_score = score_value
        save_profiles()


def show_profile_error():
    if profile_store_error:
        error_text = tiny_font.render(profile_store_error, True, (255, 120, 100))
        screen.blit(error_text, error_text.get_rect(center=(400, 440)))


async def main():
    global auth_active_field, auth_create_mode, auth_message, auth_name
    global auth_password, combo_burst_ready, combo_last_kill_at, combo_streak
    global current_user_key, fox_has_shield, game_state, high_score
    global infinity_last_spawn, jump_key_down, jumps_remaining
    global level_select_page, next_carrot_attack_at, next_rock_fire_at
    global pending_game_mode, playerY, playerY_velocity, power_rock_charges
    global running, score_value, space_held, throws_this_level

    setup_level(level)
    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        screen.fill((0, 0, 0))
        screen.blit(background, (0, 0))

        for event in pygame.event.get():
            mouse_pos = (0, 0)
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = (
                    int(event.pos[0] * SCREEN_WIDTH / display.get_width()),
                    int(event.pos[1] * SCREEN_HEIGHT / display.get_height())
                )
            if event.type == pygame.QUIT:
                running = False

            if game_state == STATE_HOME:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if LEVELS_BUTTON_RECT.collidepoint(mouse_pos):
                        if current_user_key is None:
                            pending_game_mode = STATE_LEVEL_SELECT
                            auth_message = "Sign in or create an account to save progress."
                            auth_name = ""
                            auth_password = ""
                            auth_active_field = "name"
                            auth_create_mode = False
                            game_state = STATE_AUTH
                        else:
                            start_level_selection()
                    elif INFINITY_BUTTON_RECT.collidepoint(mouse_pos):
                        if current_user_key is None:
                            pending_game_mode = STATE_INFINITY
                            auth_message = "Sign in or create an account to save scores."
                            auth_name = ""
                            auth_password = ""
                            auth_active_field = "name"
                            auth_create_mode = False
                            game_state = STATE_AUTH
                        else:
                            start_infinity_mode()
                    elif ACCOUNT_BUTTON_RECT.collidepoint(mouse_pos):
                        if current_user_key is None:
                            pending_game_mode = None
                            auth_message = ""
                            auth_name = ""
                            auth_password = ""
                            auth_create_mode = False
                            auth_active_field = "name"
                            game_state = STATE_AUTH
                        else:
                            current_user_key = None
                            high_score = 0
                    elif LEADERBOARD_BUTTON_RECT.collidepoint(mouse_pos):
                        game_state = STATE_LEADERBOARD
            elif game_state == STATE_AUTH:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if AUTH_SIGNIN_RECT.collidepoint(mouse_pos):
                        auth_create_mode = False
                        auth_message = ""
                    elif AUTH_CREATE_RECT.collidepoint(mouse_pos):
                        auth_create_mode = True
                        auth_message = ""
                    elif AUTH_NAME_RECT.collidepoint(mouse_pos):
                        auth_active_field = "name"
                    elif AUTH_PASSWORD_RECT.collidepoint(mouse_pos):
                        auth_active_field = "password"
                    elif AUTH_SUBMIT_RECT.collidepoint(mouse_pos):
                        submit_authentication()
                    elif AUTH_BACK_RECT.collidepoint(mouse_pos):
                        pending_game_mode = None
                        auth_password = ""
                        auth_message = ""
                        game_state = STATE_HOME
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pending_game_mode = None
                        auth_password = ""
                        auth_message = ""
                        game_state = STATE_HOME
                    elif event.key == pygame.K_TAB:
                        auth_active_field = (
                            "password" if auth_active_field == "name" else "name"
                        )
                    elif event.key == pygame.K_RETURN:
                        submit_authentication()
                    elif event.key == pygame.K_BACKSPACE:
                        if auth_active_field == "name":
                            auth_name = auth_name[:-1]
                        else:
                            auth_password = auth_password[:-1]
                    elif event.unicode and event.unicode.isprintable():
                        if auth_active_field == "name" and len(auth_name) < 20:
                            auth_name += event.unicode
                        elif auth_active_field == "password" and len(auth_password) < 64:
                            auth_password += event.unicode
            elif game_state == STATE_LEVEL_SELECT:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if BACK_BUTTON_RECT.collidepoint(mouse_pos):
                        game_state = STATE_HOME
                    elif LEVEL_PAGE_PREV_RECT.collidepoint(mouse_pos):
                        level_select_page = max(0, level_select_page - 1)
                    elif LEVEL_PAGE_NEXT_RECT.collidepoint(mouse_pos):
                        level_select_page = min(
                            (max_level - 1) // len(LEVEL_SELECT_RECTS),
                            level_select_page + 1
                        )
                    else:
                        first_level = level_select_page * len(LEVEL_SELECT_RECTS) + 1
                        for level_number, button_rect in enumerate(
                            LEVEL_SELECT_RECTS, start=first_level
                        ):
                            if (
                                button_rect.collidepoint(mouse_pos)
                                and level_number
                                <= user_profiles[current_user_key]["unlocked_level"]
                            ):
                                start_selected_level(level_number)
                                break
            elif game_state == STATE_LEADERBOARD:
                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and BACK_BUTTON_RECT.collidepoint(mouse_pos)
                ):
                    game_state = STATE_HOME
            elif game_state in [STATE_LEVEL, STATE_INFINITY]:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP and not jump_key_down:
                        jump_key_down = True
                        if jumps_remaining > 0:
                            if jumps_remaining == 2:
                                playerY_velocity = -FOX_FIRST_JUMP_SPEED
                            else:
                                playerY_velocity = -FOX_DOUBLE_JUMP_SPEED
                            jumps_remaining -= 1
                    elif event.key == pygame.K_SPACE:
                        space_held = True
                    elif event.key == pygame.K_x:
                        fire_combo_burst(pygame.time.get_ticks())
                if event.type == pygame.KEYUP:
                    if event.key == pygame.K_UP:
                        jump_key_down = False
                    elif event.key == pygame.K_SPACE:
                        space_held = False
            elif game_state == STATE_LEVEL_COMPLETE:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if RESTART_BUTTON_RECT.collidepoint(mouse_pos):
                        score_value = 0
                        power_rock_charges = 0
                        start_selected_level(level)
                    elif NEXT_BUTTON_RECT.collidepoint(mouse_pos):
                        if level < max_level:
                            start_selected_level(level + 1)
                        else:
                            game_state = STATE_LEVEL_SELECT
                    elif LEVEL_COMPLETE_HOME_BUTTON_RECT.collidepoint(mouse_pos):
                        game_state = STATE_HOME
            elif game_state == STATE_GAME_OVER:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if RESTART_GAME_BUTTON_RECT.collidepoint(mouse_pos):
                        score_value = 0
                        power_rock_charges = 0
                        if last_game_mode == STATE_INFINITY:
                            setup_infinity()
                        else:
                            setup_level(level)
                        reset_player()
                        game_state = last_game_mode
                    elif HOME_BUTTON_RECT.collidepoint(mouse_pos):
                        game_state = STATE_HOME

        if game_state == STATE_HOME:
            home_screen()
        elif game_state == STATE_AUTH:
            auth_screen()
        elif game_state == STATE_LEVEL_SELECT:
            level_select_screen()
        elif game_state == STATE_LEADERBOARD:
            leaderboard_screen()
        elif game_state in [STATE_LEVEL, STATE_INFINITY]:
            playerY_velocity += FOX_GRAVITY * dt
            playerY += playerY_velocity * dt
            if playerY >= SCREEN_HEIGHT - FOX_HEIGHT:
                playerY = SCREEN_HEIGHT - FOX_HEIGHT
                playerY_velocity = 0
                jumps_remaining = 2
            elif playerY <= 0:
                playerY = 0
                playerY_velocity = max(0, playerY_velocity)

            now = pygame.time.get_ticks()
            if (
                combo_streak
                and not combo_burst_ready
                and now - combo_last_kill_at > COMBO_WINDOW_MS
            ):
                combo_streak = 0
            infinity_elapsed = 0
            carrot_attack_enabled = False

            if game_state == STATE_INFINITY:
                infinity_elapsed = (now - infinity_started_at) / 1000
                spawn_interval = max(1200, 4500 - int(infinity_elapsed * 30))
                if now - infinity_last_spawn >= spawn_interval:
                    enemies.extend(
                        create_enemies(2, spawn_x=700, elapsed=infinity_elapsed)
                    )
                    infinity_last_spawn = now
                carrot_attack_enabled = infinity_elapsed >= 10
                if carrot_attack_enabled:
                    time_after_grace = infinity_elapsed - 10
                    carrot_cooldown = max(1200, 5000 - int(time_after_grace * 25))
                    carrot_speed = min(560, 320 + int(time_after_grace // 30) * 50)
            elif level >= 2:
                carrot_attack_enabled = True
                carrot_cooldown = max(1200, 5000 - (level - 2) * 500)
                carrot_speed = min(560, 320 + (level - 2) * 35)

            all_dead = True
            for rabbit in enemies:
                if not rabbit['alive']:
                    continue
                all_dead = False

                if not rabbit['jumping'] and now >= rabbit['next_jump_at']:
                    rabbit['vy'] = -rabbit['jump_speed']
                    rabbit['vx'] = -rabbit['hop_speed']
                    rabbit['jumping'] = True

                if rabbit['jumping']:
                    rabbit['vy'] += RABBIT_GRAVITY * dt
                    rabbit['y'] += rabbit['vy'] * dt
                    rabbit['x'] += rabbit['vx'] * dt
                    if rabbit['y'] >= rabbit['base_y'] and rabbit['vy'] >= 0:
                        rabbit['y'] = rabbit['base_y']
                        rabbit['vy'] = 0
                        rabbit['vx'] = 0
                        rabbit['jumping'] = False
                        rabbit['next_jump_at'] = now + random.randint(
                            *rabbit['hop_delay']
                        )

                player_rect = pygame.Rect(
                    round(playerX), round(playerY), FOX_WIDTH, FOX_HEIGHT
                )
                rabbit_rect = pygame.Rect(
                    round(rabbit['x']), round(rabbit['y']),
                    rabbit['width'], rabbit['height']
                )
                if player_rect.colliderect(rabbit_rect):
                    if fox_has_shield:
                        fox_has_shield = False
                        rabbit['x'] = playerX + FOX_WIDTH + 35
                        rabbit['next_jump_at'] = now + 800
                    else:
                        if game_state == STATE_INFINITY:
                            record_infinity_score()
                        game_state = STATE_GAME_OVER
                        break
                enemy(rabbit)

            if game_state == STATE_LEVEL and all_dead:
                complete_level()

            if game_state in [STATE_LEVEL, STATE_INFINITY]:
                active_rabbits = [rabbit for rabbit in enemies if rabbit['alive']]
                if (carrot_attack_enabled and active_rabbits
                        and next_carrot_attack_at is not None
                        and now >= next_carrot_attack_at):
                    rabbit = random.choice(active_rabbits)
                    carrot_offsets = (-150, 0, 150) if rabbit["type"] in (
                        "thrower", "boss"
                    ) else (0,)
                    for vertical_speed in carrot_offsets:
                        carrot_bullets.append({
                            'x': rabbit['x'] - carrotImg.get_width(),
                            'y': rabbit['y'] + (
                                rabbit['height'] - carrotImg.get_height()
                            ) / 2,
                            'vx': -carrot_speed,
                            'vy': vertical_speed
                        })
                    next_carrot_attack_at = now + carrot_cooldown

                player_rect = pygame.Rect(
                    round(playerX), round(playerY), FOX_WIDTH, FOX_HEIGHT
                )
                for pickup in pickups[:]:
                    target_x = playerX + FOX_WIDTH / 2
                    target_y = playerY + FOX_HEIGHT / 2
                    delta_x = target_x - pickup['x']
                    delta_y = target_y - pickup['y']
                    distance = math.hypot(delta_x, delta_y)
                    travel = min(480 * dt, distance)
                    if distance > 0:
                        pickup['x'] += delta_x / distance * travel
                        pickup['y'] += delta_y / distance * travel
                    pickup_rect = pygame.Rect(
                        round(pickup['x'] - 13), round(pickup['y'] - 13), 26, 26
                    )
                    if player_rect.colliderect(pickup_rect):
                        apply_pickup(pickup, now)
                        pickups.remove(pickup)
                        continue
                    if now - pickup['created_at'] >= 12000:
                        pickups.remove(pickup)
                        continue
                    draw_pickup(pickup)

                for carrot in carrot_bullets[:]:
                    carrot['x'] += carrot['vx'] * dt
                    carrot['y'] += carrot.get('vy', 0) * dt
                    screen.blit(carrotImg, (round(carrot['x']), round(carrot['y'])))
                    carrot_rect = pygame.Rect(
                        round(carrot['x']), round(carrot['y']),
                        carrotImg.get_width(), carrotImg.get_height()
                    )
                    if player_rect.colliderect(carrot_rect):
                        if fox_has_shield:
                            fox_has_shield = False
                            carrot_bullets.remove(carrot)
                            continue
                        if game_state == STATE_INFINITY:
                            record_infinity_score()
                        carrot_bullets.clear()
                        game_state = STATE_GAME_OVER
                        break
                    if (
                        carrot['x'] + carrotImg.get_width() < 0
                        or carrot['y'] < -carrotImg.get_height()
                        or carrot['y'] > SCREEN_HEIGHT
                    ):
                        carrot_bullets.remove(carrot)

            if game_state in [STATE_LEVEL, STATE_INFINITY]:
                if space_held and now >= next_rock_fire_at:
                    powered = power_rock_charges > 0
                    throw_angle = 0 if jumps_remaining == 0 else 45
                    rock = fire_bullet(powered, throw_angle)
                    if now < rapid_fire_until:
                        rock["vx"] *= 1.35
                        rock["vy"] *= 1.35
                    rock_projectiles.append(rock)
                    if game_state == STATE_LEVEL:
                        throws_this_level += 1
                    if powered:
                        power_rock_charges -= 1
                    stone_sound.play()
                    fire_interval = (
                        INFINITY_ROCK_FIRE_INTERVAL
                        if game_state == STATE_INFINITY else ROCK_FIRE_INTERVAL
                    )
                    if game_state != STATE_INFINITY and now < rapid_fire_until:
                        fire_interval = ROCK_FIRE_INTERVAL // 2
                    next_rock_fire_at = now + fire_interval

                for rock in rock_projectiles[:]:
                    rock['vy'] += ROCK_GRAVITY * dt
                    rock['x'] += rock['vx'] * dt
                    rock['y'] += rock['vy'] * dt
                    rock_rect = pygame.Rect(
                        round(rock['x']), round(rock['y']),
                        stoneImg.get_width(), stoneImg.get_height()
                    )
                    hit_rabbit = next(
                        (
                            rabbit for rabbit in enemies
                            if rabbit['alive'] and rock_rect.colliderect(
                                pygame.Rect(
                                    round(rabbit['x']), round(rabbit['y']),
                                    rabbit['width'], rabbit['height']
                                )
                            )
                        ),
                        None
                    )

                    if hit_rabbit is not None:
                        explosion_sound.play()
                        hit_rabbit['hp'] -= 1
                        rock_projectiles.remove(rock)
                        if hit_rabbit['hp'] > 0:
                            continue

                        score_value += 1
                        if score_value % 5 == 0:
                            power_rock_charges += 1
                        if now - combo_last_kill_at <= COMBO_WINDOW_MS:
                            combo_streak = min(MAX_COMBO_STREAK, combo_streak + 1)
                        else:
                            combo_streak = 1
                        combo_last_kill_at = now
                        if combo_streak >= MAX_COMBO_STREAK:
                            combo_burst_ready = True
                        spawn_pickup(
                            hit_rabbit['x'] + hit_rabbit['width'] / 2,
                            hit_rabbit['y'] + hit_rabbit['height'] / 2,
                            guaranteed=hit_rabbit["type"] == "boss"
                        )
                        if game_state == STATE_INFINITY:
                            record_infinity_score()
                        if hit_rabbit['respawns_left'] > 0:
                            replacement = create_rabbit(
                                hit_rabbit['row'], hit_rabbit['slot'],
                                hit_rabbit['respawns_left'] - 1, spawn_x=800,
                                rabbit_type=hit_rabbit["type"],
                                hp=hit_rabbit["max_hp"]
                            )
                            hit_rabbit.update(replacement)
                        else:
                            hit_rabbit['alive'] = False
                        continue

                    remove_rock = False
                    if rock['powered']:
                        if rock['y'] + stoneImg.get_height() >= SCREEN_HEIGHT:
                            if rock['bounces_left'] == 0:
                                remove_rock = True
                            else:
                                rock['y'] = SCREEN_HEIGHT - stoneImg.get_height()
                                rock['vy'] = -abs(rock['vy']) * 0.82
                                rock['bounces_left'] -= 1
                        elif rock['y'] <= 0:
                            if rock['bounces_left'] == 0:
                                remove_rock = True
                            else:
                                rock['y'] = 0
                                rock['vy'] = abs(rock['vy']) * 0.82
                                rock['bounces_left'] -= 1
                        if rock['x'] + stoneImg.get_width() >= SCREEN_WIDTH:
                            if rock['bounces_left'] == 0:
                                remove_rock = True
                            else:
                                rock['x'] = SCREEN_WIDTH - stoneImg.get_width()
                                rock['vx'] = -abs(rock['vx']) * 0.82
                                rock['bounces_left'] -= 1
                        if rock['vx'] < 0 and rock['x'] <= playerX + FOX_WIDTH:
                            remove_rock = True
                    elif (rock['x'] + stoneImg.get_width() >= SCREEN_WIDTH
                            or rock['y'] <= 0
                            or rock['y'] + stoneImg.get_height() >= SCREEN_HEIGHT):
                        remove_rock = True

                    if remove_rock:
                        rock_projectiles.remove(rock)
                        continue
                    if rock['powered']:
                        pygame.draw.circle(
                            screen, (255, 230, 100),
                            (round(rock['x'] + stoneImg.get_width() / 2),
                             round(rock['y'] + stoneImg.get_height() / 2)),
                            22, 2
                        )
                    screen.blit(stoneImg, (round(rock['x']), round(rock['y'])))

            player(playerX, playerY)
            show_score(10, 10)
            show_power_rocks()
            show_combat_status(now)
            if game_state == STATE_INFINITY:
                show_high_score()
            if game_state == STATE_LEVEL:
                show_level(350, 10)
                challenge_text = tiny_font.render(
                    level_challenge, True, (255, 230, 160)
                )
                screen.blit(challenge_text, (230, 48))
            if fox_has_shield:
                pygame.draw.circle(
                    screen, (100, 240, 150),
                    (round(playerX + FOX_WIDTH / 2), round(playerY + FOX_HEIGHT / 2)),
                    40, 2
                )
        elif game_state == STATE_LEVEL_COMPLETE:
            level_complete_text()
            draw_restart_button()
            draw_next_button()
            draw_level_complete_home_button()
        elif game_state == STATE_GAME_OVER:
            game_over_text()
            draw_restart_level_button()
            draw_home_button()

        show_profile_error()
        pygame.transform.smoothscale(screen, display.get_size(), display)
        pygame.display.flip()
        await asyncio.sleep(0)


asyncio.run(main())
