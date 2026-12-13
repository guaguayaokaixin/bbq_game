import pygame
import random
import sys
import json
import os
import io
try:
    pygame.mixer.pre_init(44100, -16, 2, 1024)
except Exception:
    pass
pygame.init()
try:
    pygame.mixer.init()
except Exception:
    pass
audio_ok = pygame.mixer.get_init() is not None
try:
    pygame.mixer.set_num_channels(16)
except Exception:
    pass
BGM_VOLUME = 0.25
SFX_VOLUME = 0.9
# ====================== 基础配置 ======================
SCREEN_W = 540
SCREEN_H = 960
# 窗口缩放比例：想更小就把 0.8 改成 0.75；想更大可以改成 0.85 或 1.0
WINDOW_SCALE = 0.8
WINDOW_W = int(SCREEN_W * WINDOW_SCALE)
WINDOW_H = int(SCREEN_H * WINDOW_SCALE)
window = pygame.display.set_mode((WINDOW_W, WINDOW_H))
screen = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
pygame.display.set_caption("瓜瓜烧烤店")
clock = pygame.time.Clock()
FPS = 60

def get_events():
    events = []
    for event in pygame.event.get():
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            x, y = event.pos
            event.pos = (x / WINDOW_SCALE, y / WINDOW_SCALE)
        events.append(event)
    return events

def mouse_pos():
    x, y = pygame.mouse.get_pos()
    return (x / WINDOW_SCALE, y / WINDOW_SCALE)

def present():
    scaled = pygame.transform.smoothscale(screen, window.get_size())
    window.blit(scaled, (0, 0))
    pygame.display.flip()

# ========= 修改：对局HUD向下偏移，电脑端避免被遮挡，手机上线把 OFFSET_HUD = 0 =========
OFFSET_HUD = 0

# 颜色
COLOR_WALL = (210, 185, 145)
COLOR_FLOOR = (215, 160, 110)
COLOR_TOP_BAR = (92, 55, 30)
COLOR_GRILL_BG = (60, 60, 60)
COLOR_GRILL_LINE = (35, 35, 35)
COLOR_FIRE = (255, 110, 25)
COLOR_HEART = (230, 50, 70)
WHITE = (255, 255, 255)
BLACK = (15, 15, 15)
YELLOW_GOLD = (250, 205, 50)
BURNT = (30, 30, 30)
ORANGE = (240, 150, 50)
GRAY_LOCK = (120, 120, 120)
GRAY_UNLOCK = (70, 160, 90)
PURPLE_SHOP = (160,130,200)
# 字体兜底
try:
    font = pygame.font.SysFont("simhei", 20)
    font_small = pygame.font.SysFont("simhei", 16)
    font_big = pygame.font.SysFont("simhei", 28)
except Exception:
    font = pygame.font.SysFont("arial", 20)
    font_small = pygame.font.SysFont("arial", 16)
    font_big = pygame.font.SysFont("arial", 28)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ASSET_CACHE = {}

def load_asset(rel_path, w=None, h=None, cover=False):
    """加载图片；失败或缺失返回 None，调用方走色块兜底。cover 保持比例居中裁剪。"""
    key = (rel_path, w, h, cover)
    if key in _ASSET_CACHE:
        return _ASSET_CACHE[key]
    img = None
    full_path = os.path.join(BASE_DIR, rel_path)
    if os.path.exists(full_path):
        try:
            with open(full_path, "rb") as f:
                raw = io.BytesIO(f.read())
            img = pygame.image.load(raw).convert_alpha()
            if w and h and cover:
                scale = max(w / img.get_width(), h / img.get_height())
                nw, nh = int(img.get_width() * scale), int(img.get_height() * scale)
                img = pygame.transform.smoothscale(img, (nw, nh))
                x, y = (nw - w) // 2, (nh - h) // 2
                img = img.subsurface(pygame.Rect(x, y, w, h)).copy()
            elif w is not None or h is not None:
                if w is None:
                    w = max(1, int(img.get_width() * h / img.get_height()))
                elif h is None:
                    h = max(1, int(img.get_height() * w / img.get_width()))
                img = pygame.transform.smoothscale(img, (w, h))
        except Exception:
            img = None
    _ASSET_CACHE[key] = img
    return img

_SOUND_CACHE = {}
_SOUND_MISSING = set()
AUDIO_EXTS = (".mp3", ".ogg", ".wav", ".m4a", ".aac", ".flac", ".wma", ".opus", ".mid", ".mod", ".xm", ".it")
SOUND_EVENTS = {"click", "cash", "ready", "flip", "place", "pickup", "purchase", "trash", "angry", "win", "fail", "grill", "sizzle", "fry"}
SFX_KEYWORDS = ("button", "click", "cash", "money", "ready", "flip", "place", "pickup", "purchase", "trash",
                "angry", "win", "fail", "grill", "sizzle", "fry", "frying", "cook", "cooking", "oil",
                "effect", "sfx", "sound", "音效", "按钮", "收钱", "生气", "失败", "成功", "翻面", "拿起",
                "丢弃", "购买", "烤", "炸", "滋滋")

def is_sfx_audio(path):
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    return stem in SOUND_EVENTS or any(keyword in stem for keyword in SFX_KEYWORDS)

def load_sound_from_path(path):
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        with open(path, "rb") as f:
            raw = f.read()
        return pygame.mixer.Sound(io.BytesIO(raw))

def write_audio_debug(reason=""):
    try:
        if not bgm_playlist:
            bgm_playlist.extend(find_bgm_files())
        lines = [
            f"BASE_DIR={BASE_DIR}",
            f"audio_ok={audio_ok}",
            f"mixer_init={pygame.mixer.get_init()}",
            f"game_sound={game_sound}",
            f"BGM数量={len(bgm_playlist)}",
            f"原因={reason}",
            "",
            "BGM文件:",
        ]
        lines.extend(bgm_playlist or ["（无）"])
        lines.append("")
        lines.append("音效搜索目录:")
        lines.extend(candidate_sound_dirs() or ["（未找到音效文件夹）"])
        lines.append("")
        lines.append("音效文件:")
        for event in sorted(SOUND_EVENTS):
            lines.append(f"{event}: {find_sound_path(event) or '未找到'}")
        lines.append("")
        lines.append("目录下识别到的音频:")
        for dirpath, _, files in os.walk(BASE_DIR):
            for fn in files:
                _, ext = os.path.splitext(fn)
                if ext.lower() in AUDIO_EXTS:
                    lines.append(os.path.join(dirpath, fn))
        debug_path = os.path.join(BASE_DIR, "audio_debug.txt")
        with open(debug_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except Exception:
        pass

def candidate_sound_dirs():
    roots = [BASE_DIR, os.path.dirname(BASE_DIR)]
    dirs = []
    seen = set()
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        direct = os.path.join(root, "音效")
        if os.path.isdir(direct) and direct not in seen:
            seen.add(direct)
            dirs.append(direct)
        for dirpath, _, _ in os.walk(root):
            if os.path.basename(dirpath) == "音效" and dirpath not in seen:
                seen.add(dirpath)
                dirs.append(dirpath)
    return dirs

def find_sound_paths(name):
    ext_priority = {".wav": 0, ".ogg": 1, ".mp3": 2}
    exact_matches = []
    folder_matches = []
    for root in candidate_sound_dirs():
        for dirpath, _, files in os.walk(root):
            folder_stem = os.path.splitext(os.path.basename(dirpath))[0].lower()
            matched = []
            for fn in files:
                stem, ext = os.path.splitext(fn)
                if ext.lower() not in AUDIO_EXTS:
                    continue
                full = os.path.join(dirpath, fn)
                item = (ext_priority.get(ext.lower(), 9), full)
                if stem.lower() == name.lower():
                    exact_matches.append(item)
                matched.append(item)
            if folder_stem == name.lower():
                folder_matches.extend(matched)
    exact_matches.sort()
    folder_matches.sort()
    paths = [full for _, full in exact_matches]
    paths += [full for _, full in folder_matches if full not in paths]
    return paths

def find_sound_path(name):
    paths = find_sound_paths(name)
    return paths[0] if paths else None

def play_sound(name, volume=SFX_VOLUME):
    if not game_sound or not audio_ok or name in _SOUND_MISSING:
        return
    try:
        if name in _SOUND_CACHE:
            sound = _SOUND_CACHE[name]
        else:
            sound = None
            last_error = None
            for path in find_sound_paths(name):
                try:
                    sound = load_sound_from_path(path)
                    break
                except Exception as e:
                    last_error = e
                    print(f"[音效格式不可用] {path}: {e}")
            if sound is None:
                _SOUND_MISSING.add(name)
                if last_error:
                    print(f"[音效加载失败] {name}: {last_error}")
                return
            sound.set_volume(volume)
            _SOUND_CACHE[name] = sound
        channel = pygame.mixer.find_channel(force=True)
        if channel is not None:
            channel.play(sound)
        else:
            sound.play()
    except Exception as e:
        print(f"[音效播放失败] {name}: {e}")

bgm_playlist = []
bgm_queue = []
_bgm_buffer = None

def find_bgm_files():
    paths = []
    seen = set()
    folder_names = ("BGM", "bgm", "音乐", "Music", "music", "背景音乐", "BGM音乐")
    roots = [BASE_DIR, os.path.dirname(BASE_DIR)]
    for root in roots:
        for folder in folder_names:
            dir_path = os.path.join(root, folder)
            if not os.path.isdir(dir_path):
                continue
            for dirpath, _, files in os.walk(dir_path):
                for fn in files:
                    stem, ext = os.path.splitext(fn)
                    full = os.path.join(dirpath, fn)
                    if ext.lower() in AUDIO_EXTS and not is_sfx_audio(full) and full not in seen:
                        seen.add(full)
                        paths.append(full)
    dir_path = os.path.join(BASE_DIR, "音效")
    if os.path.isdir(dir_path):
        for dirpath, _, files in os.walk(dir_path):
            for fn in files:
                stem, ext = os.path.splitext(fn)
                full = os.path.join(dirpath, fn)
                if ext.lower() in AUDIO_EXTS and stem.lower().startswith("bgm") and not is_sfx_audio(full) and full not in seen:
                    seen.add(full)
                    paths.append(full)
    return paths

_bgm_failed = set()

def play_bgm():
    global _bgm_buffer, bgm_queue
    if not game_sound or not audio_ok:
        return
    try:
        if pygame.mixer.music.get_busy():
            return
        if not bgm_playlist:
            bgm_playlist.extend(find_bgm_files())
        available = [p for p in bgm_playlist if p not in _bgm_failed]
        if not available:
            write_audio_debug("未找到可用BGM")
            return
        bgm_queue = [p for p in bgm_queue if p in available]
        if not bgm_queue:
            bgm_queue = available[:]
            random.shuffle(bgm_queue)
        path = bgm_queue.pop(0)
        try:
            with open(path, "rb") as f:
                raw = f.read()
            _bgm_buffer = io.BytesIO(raw)
            pygame.mixer.music.load(_bgm_buffer)
        except Exception:
            _bgm_buffer = None
            pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(BGM_VOLUME)
        pygame.mixer.music.play(0)
    except Exception as e:
        _bgm_failed.add(path)
        print(f"[BGM加载失败] {path}: {e}")
        write_audio_debug(f"BGM加载失败: {path}: {e}")

def stop_bgm():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass

_CUSTOMER_CACHE = {}
def load_customer_image(rel_path, size=130):
    key = (rel_path, size)
    if key in _CUSTOMER_CACHE:
        return _CUSTOMER_CACHE[key]
    img = load_asset(rel_path)
    if img is not None:
        bounds = img.get_bounding_rect()
        if bounds.width > 0 and bounds.height > 0:
            img = img.subsurface(bounds).copy()
        img = pygame.transform.smoothscale(img, (size, size))
    _CUSTOMER_CACHE[key] = img
    return img

def draw_alarm_clock(surface, x, y, vibrate=False):
    dx = random.randint(-3, 3) if vibrate else 0
    dy = random.randint(-2, 2) if vibrate else 0
    x, y = x + dx, y + dy
    pygame.draw.circle(surface, (245, 235, 200), (x, y), 15)
    pygame.draw.circle(surface, (80, 60, 40), (x, y), 15, 2)
    pygame.draw.line(surface, (80, 60, 40), (x, y), (x, y - 8), 2)
    pygame.draw.line(surface, (80, 60, 40), (x, y), (x + 6, y + 2), 2)
    pygame.draw.circle(surface, (80, 60, 40), (x, y), 2)
    pygame.draw.line(surface, (80, 60, 40), (x - 9, y - 13), (x - 13, y - 17), 3)
    pygame.draw.line(surface, (80, 60, 40), (x + 9, y - 13), (x + 13, y - 17), 3)
    pygame.draw.line(surface, (80, 60, 40), (x - 7, y + 13), (x - 10, y + 17), 3)
    pygame.draw.line(surface, (80, 60, 40), (x + 7, y + 13), (x + 10, y + 17), 3)

# ====================== 食物图鉴 ======================
foods = [
    {"name": "土豆",   "shape": [(0, 0)],                        "profit": 5,  "single_time": 3,  "color": (210, 170, 80), "unlock": 1},
    {"name": "烤虾",   "shape": [(0, 0)],                        "profit": 8,  "single_time": 5,  "color": (180, 70, 50),  "unlock": 1},
    {"name": "肥牛卷", "shape": [(0, 0)],                        "profit": 10, "single_time": 15, "color": (190, 90, 80),  "unlock": 2},
    {"name": "烤鸡翅",   "shape": [(0, 0)],                        "profit": 15, "single_time": 10, "color": (160, 90, 60),  "unlock": 2},
    {"name": "烤鱼",   "shape": [(0, 0), (0, 1)],                "profit": 20, "single_time": 20, "color": (70, 70, 70),   "unlock": 4},
    {"name": "肉串",   "shape": [(0, 0), (1, 0)],                "profit": 25, "single_time": 20, "color": (130, 50, 40),  "unlock": 4},
    {"name": "烤扇贝", "shape": [(0, 0)],                        "profit": 20, "single_time": 30, "color": (100, 110, 120),"unlock": 7},
    {"name": "鸡腿",   "shape": [(0, 0), (0, 1), (1, 0)],        "profit": 30, "single_time": 30, "color": (140, 80, 50),  "unlock": 7},
    {"name": "烤鱿鱼", "shape": [(0, 0), (0, 1), (1, 0), (1, 1)],"profit": 40, "single_time": 40, "color": (90, 60, 80),   "unlock": 11},
    {"name": "烤牛排", "shape": [(0, 0), (0, 1)],                "profit": 40, "single_time": 35, "color": (80, 40, 30),   "unlock": 11},
]

FOOD_ASSET = {
    "土豆": "盘子和食物/土豆.png",
    "烤虾": "盘子和食物/烤虾.png",
    "肥牛卷": "盘子和食物/肥牛卷.png",
    "烤鸡翅": "盘子和食物/烤鸡翅.png",
    "烤鱼": "盘子和食物/烤鱼.png",
    "肉串": "盘子和食物/肉串.png",
    "烤扇贝": "盘子和食物/烤扇贝.png",
    "鸡腿": "盘子和食物/鸡腿.png",
    "烤鱿鱼": "盘子和食物/烤鱿鱼.png",
    "烤牛排": "盘子和食物/烤牛排.png",
}

# ====================== 30 关配置表 ======================
_FOOD_MAP = {f["name"]: f for f in foods}
LEVELS = [
    {"foods": ["土豆"], "max_c": 2, "spawn": (3.0, 5.0), "w": (6, 4, 0)},
    {"foods": ["烤虾"], "max_c": 2, "spawn": (3.0, 5.0), "w": (6, 4, 0)},
    {"foods": ["烤虾", "肥牛卷"], "max_c": 2, "spawn": (2.5, 4.5), "w": (55, 45, 0)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅"], "max_c": 3, "spawn": (2.5, 4.5), "w": (50, 40, 10)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅"], "max_c": 3, "spawn": (2.5, 4.5), "w": (50, 40, 10)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼"], "max_c": 3, "spawn": (2.0, 4.0), "w": (45, 40, 15)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串"], "max_c": 3, "spawn": (2.0, 4.0), "w": (45, 40, 15)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝"], "max_c": 3, "spawn": (2.0, 4.0), "w": (45, 40, 15)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝"], "max_c": 3, "spawn": (1.8, 3.8), "w": (42, 40, 18)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿"], "max_c": 3, "spawn": (1.8, 3.8), "w": (42, 40, 18)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼"], "max_c": 3, "spawn": (1.6, 3.6), "w": (40, 40, 20)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.6, 3.6), "w": (38, 40, 22)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.6, 3.6), "w": (38, 40, 22)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.5, 3.5), "w": (36, 40, 24)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.5, 3.5), "w": (36, 40, 24)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.5, 3.5), "w": (34, 40, 26)},
    {"foods": ["肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.5, 3.5), "w": (34, 40, 26)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.3, 3.3), "w": (32, 40, 28)},
    {"foods": ["烤虾", "肥牛卷", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.3, 3.3), "w": (32, 40, 28)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.3, 3.3), "w": (30, 38, 32)},
    {"foods": ["肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.2, 3.2), "w": (30, 38, 32)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.2, 3.2), "w": (28, 38, 34)},
    {"foods": ["烤虾", "肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.2, 3.2), "w": (28, 38, 34)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.2, 3.2), "w": (26, 36, 38)},
    {"foods": ["肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 3.0), "w": (26, 36, 38)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 3.0), "w": (25, 35, 40)},
    {"foods": ["烤虾", "肥牛卷", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 3.0), "w": (25, 35, 40)},
    {"foods": ["肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 3.0), "w": (24, 34, 42)},
    {"foods": ["烤虾", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 2.8), "w": (22, 34, 44)},
    {"foods": ["肥牛卷", "烤鸡翅", "烤鱼", "肉串", "烤扇贝", "鸡腿", "烤鱿鱼", "烤牛排"], "max_c": 3, "spawn": (1.0, 2.8), "w": (20, 34, 46)},
]
def level_cfg(level):
    return LEVELS[level - 1]

def level_food_names(level):
    if level == 1:
        return ["土豆"]
    if level == 2:
        return ["烤鸡翅", "烤虾"]
    if level == 3:
        return ["烤鸡翅", "烤虾", "烤鱼"]
    if level == 4:
        return ["烤鸡翅", "烤鱼", "肉串"]
    rng = random.Random(level * 7919 + 13)
    if level <= 10:
        return rng.sample(["烤鸡翅", "烤虾", "烤鱼", "肉串", "鸡腿"], 4)
    if level <= 20:
        return rng.sample(["烤鸡翅", "烤虾", "烤鱼", "肉串", "肥牛卷", "鸡腿", "烤扇贝"], 6)
    return rng.sample([n for n in _FOOD_MAP if n != "土豆"], 8)

def unlocked_foods(level):
    return [_FOOD_MAP[n] for n in level_food_names(level)]

# ====================== 30关数值【大幅加长时间、降低奖杯目标】 ======================
# 第1关120秒，第30关420秒；收入基数降低，铜银金倍率下调
level_data = []
for lv in range(1, 31):
    t = int(round(120 + (lv - 1) * (300 / 29)))
    base = 30 + (lv ** 1.45) * 3.8
    level_data.append({
        "time": t,
        "bronze": int(base),
        "silver": int(base * 1.4),
        "gold": int(base * 1.8),
    })
# 第1关单独门槛
level_data[0].update({"time":120,"bronze":20, "silver":32, "gold":45})

patience_tiers = {
    "high":      {"rate": 0.025, "label": "耐心高"},
    "normal":    {"rate": 0.050, "label": "普通"},
    "impatient": {"rate": 0.085, "label": "急躁"},
}
customer_styles = [
    {"skin": (250, 220, 190), "cloth": (120, 170, 220), "bubble": (220, 235, 255)},
    {"skin": (240, 200, 160), "cloth": (220, 130, 130), "bubble": (255, 225, 225)},
    {"skin": (235, 210, 175), "cloth": (130, 210, 140), "bubble": (225, 255, 230)},
    {"skin": (252, 230, 205), "cloth": (200, 160, 230), "bubble": (245, 230, 255)},
    {"skin": (225, 185, 145), "cloth": (230, 190, 110), "bubble": (255, 245, 220)},
]
def customer_pool(level):
    if level <= 5:
        return list(range(1, 6))
    if level <= 10:
        return list(range(1, 8))
    if level <= 15:
        return list(range(1, 9))
    if level <= 28:
        return list(range(1, 10))
    return list(range(1, 11))

def customer_cid(level):
    # 1 白领男, 2 小男孩, 3 老太太, 4 小女孩, 5 妇女,
    # 6 老大爷, 7 蓝领, 8 精英女, 9 自由职业者, 10 时尚女孩
    if level <= 5:
        return random.choice([1, 2, 3, 4, 5])
    if level <= 10:
        return random.choice([1, 2, 3, 4, 5, 6, 7])
    if level <= 15:
        return 8 if random.random() < 0.3 else random.choice([1, 2, 3, 4, 5, 6, 7])
    if level <= 28:
        return random.randint(1, 9)
    return 10 if random.random() < 0.35 else random.randint(1, 9)

class Customer:
    def __init__(self, pos_x, pos_y, level):
        self.order = random.choice(unlocked_foods(level))
        self.x = pos_x
        self.y = pos_y
        self.hearts = 5
        self.max_hearts = 5
        w = level_cfg(level)["w"]
        tiers = ["high", "normal", "impatient"]
        weights = [w[0], w[1], w[2]]
        if weights[2] <= 0:
            tiers, weights = tiers[:2], weights[:2]
        tier = random.choices(tiers, weights=weights)[0]
        self.patience = patience_tiers[tier]
        self.rate = self.patience["rate"]
        self.style = random.choice(customer_styles)
        self.cid = customer_cid(level)
        self.state = "normal"
        self.happy_timer = 0.0
        self.angry_timer = 0.0
        self.leave = False
    def update(self, dt):
        if self.state == "happy":
            self.happy_timer -= dt / 1000
            if self.happy_timer <= 0:
                self.leave = True
            return
        if self.hearts <= 0:
            self.hearts = 0
            if self.state != "angry_wait":
                self.state = "angry_wait"
                self.angry_timer = 2.0
                play_sound("angry")
            self.angry_timer -= dt / 1000
            if self.angry_timer <= 0:
                self.leave = True
            return
        self.hearts -= self.rate * dt / 1000
        if self.hearts < 0:
            self.hearts = 0
    def _expression(self):
        if self.state == "happy":
            return "happy"
        if self.state == "angry_wait":
            return "angry"
        if self.hearts < 2.58:
            return "worried"
        return "wait"

    def draw_bubble(self, surface):
        bubble = pygame.Rect(self.x + 35, self.y - 120, 72, 100)
        pygame.draw.rect(surface, WHITE, bubble, border_radius=10)
        pygame.draw.rect(surface, BLACK, bubble, 2, border_radius=10)
        order_img = load_food_drawable(self.order["name"], "全熟", w=56, h=48)
        if order_img is not None:
            order_rect = order_img.get_rect(centerx=bubble.centerx, top=bubble.top + 10)
            surface.blit(order_img, order_rect)
        else:
            pygame.draw.circle(surface, self.order["color"],
                               (bubble.centerx, bubble.top + 34), 18)

    def draw_body(self, surface):
        exp = self._expression()
        prefix = {
            "wait": "睁眼等待/wait_",
            "worried": "睁眼着急/worried_",
            "angry": "睁眼愤怒/angry_",
            "happy": "睁眼大笑/happy_",
            "closed_wait": "闭眼等待/closed_wait_",
        }[exp]
        img = load_customer_image(f"{prefix}{self.cid:02d}.png", 130)
        if img is not None:
            surface.blit(img, img.get_rect(center=(self.x, self.y)))
        else:
            pygame.draw.rect(surface, self.style["cloth"],
                             [self.x - 45, self.y - 10, 90, 70], border_radius=12)
            pygame.draw.circle(surface, self.style["skin"], (self.x, self.y - 35), 36)

    def draw_hearts(self, surface):
        if self.state in ("happy", "angry_wait"):
            return
        for i in range(self.max_hearts):
            hx = self.x - (self.max_hearts - 1) * 10 + i * 20
            hy = TABLE_Y + 12
            if i < int(self.hearts):
                pygame.draw.circle(surface, COLOR_HEART, (hx, hy), 8)
            else:
                pygame.draw.circle(surface, (180, 180, 180), (hx, hy), 8, 2)

    def check_click(self, mx, my):
        dist = ((mx - self.x) ** 2 + (my - self.y) ** 2) ** 0.5
        return dist < 65
class Coin:
    def __init__(self, x, y, value):
        self.x = x
        self.y = y
        self.value = value
        self.radius = 22
    def draw(self, surface):
        pygame.draw.circle(surface, YELLOW_GOLD, (self.x, self.y), self.radius)
        pygame.draw.circle(surface, (200, 150, 20), (self.x, self.y), self.radius, 2)
        t = font_big.render(str(self.value), True, BLACK)
        r = t.get_rect(center=(self.x, self.y))
        surface.blit(t, r)
    def check_click(self, mx, my):
        dx = mx - self.x
        dy = my - self.y
        return dx * dx + dy * dy <= self.radius * self.radius
# ====================== 存档 ======================
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bbq_save.json")
level_record = [0] * 30
rank_list = [(200, "瓜瓜"), (120, "小明"), (80, "小红")]
gold = 0
owned_grills = [1]
grill_type = 1
drink_inventory = {"可乐": 0, "橙汁": 0, "牛奶": 0}
if os.path.exists(SAVE_FILE):
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        level_record = data.get("record", [0] * 30)
        rank_list = [tuple(x) for x in data.get("rank", rank_list)]
        gold = data.get("gold", 0)
        owned_grills = data.get("owned_grills", [1])
        grill_type = data.get("grill_type", 1)
        saved_drinks = data.get("drinks", {})
        for k in drink_inventory:
            drink_inventory[k] = saved_drinks.get(k, 0)
        if grill_type not in owned_grills:
            owned_grills.append(grill_type)
    except Exception:
        pass
def save_game():
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"record": level_record, "rank": rank_list, "gold": gold,
                       "owned_grills": owned_grills, "grill_type": grill_type,
                       "drinks": drink_inventory}, f, ensure_ascii=False)
    except Exception:
        pass
# ====================== 烤架参数 ======================
BG_H = SCREEN_H // 3
TABLE_Y = BG_H
GRILL_COLS = 3
GRILL_ROWS = 2
CELL_SIZE = 76
grill_x = 0
grill_y = 470
grill_w = 0
grill_h = 0
GRILL_PAD_X = 20
GRILL_PAD_Y = 18
GRILL_DEFS = {
    1: {"cols": 3, "rows": 2, "asset": "烤炉/烤炉1.png", "price": 2800, "unlock_level": 1, "label": "烤炉1"},
    2: {"cols": 4, "rows": 3, "asset": "烤炉/烤炉2.png", "price": 5200, "unlock_level": 9, "label": "烤炉2"},
    3: {"cols": 5, "rows": 3, "asset": "烤炉/烤炉3.png", "price": 11880, "unlock_level": 17, "label": "烤炉3"},
}
def grill_unlocked(g):
    if g == 1:
        return True
    return level_record[GRILL_DEFS[g]["unlock_level"] - 2] > 0

def apply_grill_layout():
    global GRILL_COLS, GRILL_ROWS, CELL_SIZE, grill_x, grill_y, grill_w, grill_h
    d = GRILL_DEFS[grill_type]
    GRILL_COLS, GRILL_ROWS = d["cols"], d["rows"]
    avail_w, avail_h = SCREEN_W - 40, 280
    CELL_SIZE = min(110, avail_w // GRILL_COLS, avail_h // GRILL_ROWS)
    grill_w = GRILL_COLS * CELL_SIZE
    grill_h = GRILL_ROWS * CELL_SIZE
    grill_x = (SCREEN_W - grill_w) // 2
    grill_y = 390

def level_background(level):
    if level <= 10:
        return "背景/街边.png"
    if level <= 20:
        return "背景/海边.png"
    return "背景/营地.png"

def level_table_asset(level):
    table_no = 1 if level <= 10 else 2 if level <= 20 else 3
    return f"桌子/桌子{table_no}.png"

DRINKS = {
    "可乐": {"hearts": 1, "price": 888, "bottle": "瓶装饮料/可乐.png", "cup": "杯子饮料/可乐杯.png"},
    "橙汁": {"hearts": 2, "price": 1600, "bottle": "瓶装饮料/橙汁.png", "cup": "杯子饮料/橙汁杯.png"},
    "牛奶": {"hearts": 3, "price": 2500, "bottle": "瓶装饮料/牛奶.png", "cup": "杯子饮料/牛奶杯.png"},
}
FOOD_SOURCE = {
    "土豆": "01_土豆片",
    "烤鸡翅": "02_烤鸡翅",
    "烤虾": "03_烤虾",
    "烤鱼": "04_烤鱼",
    "肉串": "05_肉串",
    "肥牛卷": "06_肥牛金针菇卷",
    "烤扇贝": "07_烤扇贝",
    "烤鱿鱼": "08_烤鱿鱼",
    "鸡腿": "09_鸡腿",
    "烤牛排": "10_烤牛排",
}
FOOD_FLIP = {
    "土豆": "h",
    "烤鸡翅": "v",
    "烤虾": "h",
    "烤鱼": "v",
    "肉串": "h",
    "肥牛卷": "v",
    "鸡腿": "diag",
    "烤扇贝": "rotate180",
    "烤鱿鱼": "h",
    "烤牛排": "v",
}
FOOD_STAGE_DIR = "食材/烧烤食物素材_PNG"
_STAGE_FILE_CACHE = None

def _stage_file_index():
    global _STAGE_FILE_CACHE
    if _STAGE_FILE_CACHE is None:
        _STAGE_FILE_CACHE = {}
        for root, _, files in os.walk(BASE_DIR):
            for fn in files:
                if fn.lower().endswith(".png"):
                    stem = os.path.splitext(fn)[0]
                    _STAGE_FILE_CACHE[stem] = os.path.join(root, fn)
    return _STAGE_FILE_CACHE

def food_stage_path(food_name, stage):
    stem = f"{FOOD_SOURCE[food_name]}_{stage}"
    found = _stage_file_index().get(stem)
    if found:
        return os.path.relpath(found, BASE_DIR)
    return f"{FOOD_STAGE_DIR}/{stem}.png"

def food_stage(obj):
    if obj["burnt"]:
        return "烤糊"
    if obj["ready"] or obj["need_flip"]:
        return "全熟"
    st = obj["food"]["single_time"]
    phase = obj["phase_elapsed"] if obj["flipped"] else obj["elapsed"]
    ratio = min(1.0, phase / st if st else 1)
    if not obj["flipped"]:
        if ratio < 0.5:
            return "全生"
        if ratio < 1.0:
            return "半熟"
    else:
        if ratio < 0.5:
            return "全生"
        if ratio < 1.0:
            return "半熟"
    return "全熟"

def transform_flip(img, style):
    if style == "h":
        return pygame.transform.flip(img, True, False)
    if style == "v":
        return pygame.transform.flip(img, False, True)
    if style == "rotate180":
        return pygame.transform.rotate(img, 180)
    if style == "diag":
        return pygame.transform.flip(pygame.transform.rotate(img, 90), True, False)
    return img

def load_food_drawable(name, stage, w=None, h=None, burnt=False):
    img = load_asset(food_stage_path(name, stage))
    if img is not None and (w or h):
        if w and h:
            scale = min(w / img.get_width(), h / img.get_height())
        elif w:
            scale = w / img.get_width()
        else:
            scale = h / img.get_height()
        nw = max(1, int(img.get_width() * scale))
        nh = max(1, int(img.get_height() * scale))
        img = pygame.transform.smoothscale(img, (nw, nh))
    if img is not None and burnt:
        img = img.copy()
        img.fill((55, 45, 40), special_flags=pygame.BLEND_RGBA_MULT)
    return img
cur_max_c = 3
cur_spawn = (3.0, 5.0)
customer_positions = [
    {"x": 120, "y": 275},
    {"x": 270, "y": 275},
    {"x": 420, "y": 275},
]
BOWL_COLS = 4
BOWL_ROWS_MAX = 2
BOWL_COL_W = 122
BOWL_ROW_H = 82
BOWL_START_Y = 705
BOWL_RADIUS = 58
state = "hall"
shop_page = 0
home_focus = 0
now_level = 1
level_money = 0
game_pause = False
game_sound = True
show_setting = False
time_remaining = 0
level_end = False
trophy_rank = 0
trophy_text = ""
rank_submitted = False
grill_grid = []
customers = []
next_customer_timer = 0
hand_food = None
hand_drink = None
drink_slots = []
coin_list = []
bowl_list = []
trash_rect = pygame.Rect(430, 855, 100, 60)
setting_btn_rect = pygame.Rect(405, 10 + OFFSET_HUD, 80, 36)
setting_panel = pygame.Rect(120, 300, 300, 280)
setting_anim = 1.0
setting_closing = False
btn_setting_continue = pygame.Rect(150, 330, 240, 44)
btn_setting_replay = pygame.Rect(150, 390, 240, 44)
btn_setting_sound = pygame.Rect(150, 450, 240, 44)
btn_setting_hall = pygame.Rect(150, 510, 240, 44)

def open_setting():
    global show_setting, setting_closing, setting_anim
    show_setting = True
    setting_closing = False
    setting_anim = 0.0

def handle_setting_click(mx, my):
    global state, game_pause, game_sound, show_setting, setting_closing
    if btn_setting_continue.collidepoint(mx, my):
        setting_closing = True
        game_pause = False
    elif btn_setting_replay.collidepoint(mx, my):
        if state == "game":
            reset_level()
        setting_closing = True
        game_pause = False
    elif btn_setting_sound.collidepoint(mx, my):
        game_sound = not game_sound
        if game_sound:
            play_bgm()
        else:
            stop_bgm()
        play_sound("click")
    elif btn_setting_hall.collidepoint(mx, my):
        state = "hall"
        show_setting = False
        setting_closing = False
        game_pause = False
        save_game()

def draw_setting_ui(dt_sec=0.0):
    global setting_anim, show_setting, setting_closing, bgm_playlist
    pygame.draw.rect(screen, (100, 170, 90), setting_btn_rect, border_radius=6)
    screen.blit(font.render("设置", True, WHITE),
                 (setting_btn_rect.x + 18, setting_btn_rect.y + 8))
    if show_setting:
        if setting_closing:
            setting_anim = max(0.0, setting_anim - dt_sec * 6)
            if setting_anim <= 0:
                show_setting = False
                setting_closing = False
        else:
            setting_anim = min(1.0, setting_anim + dt_sec * 6)
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, int(190 * setting_anim)))
        screen.blit(overlay, (0, 0))
        panel_w, panel_h = int(300 * setting_anim), int(280 * setting_anim)
        panel = pygame.Rect(SCREEN_W // 2 - panel_w // 2, 400 - panel_h // 2, panel_w, panel_h)
        pygame.draw.rect(screen, (50, 50, 50), panel, border_radius=12)
        pygame.draw.rect(screen, (80, 80, 80), panel, 3, border_radius=12)
        level_text = font_big.render(f"第{now_level}关", True, YELLOW_GOLD)
        level_text_rect = level_text.get_rect(topright=(panel.right - 16, panel.top + 14))
        screen.blit(level_text, level_text_rect)
        if not bgm_playlist:
            bgm_playlist.extend(find_bgm_files())
        if not audio_ok:
            audio_status = "音频设备不可用"
        elif not bgm_playlist:
            audio_status = "未找到BGM；见audio_debug.txt"
        elif not find_sound_path("click"):
            audio_status = f"BGM {len(bgm_playlist)}首；点击音缺失"
        else:
            audio_status = f"BGM {len(bgm_playlist)}首；音频正常"
        status_surf = font_small.render(audio_status, True, WHITE)
        screen.blit(status_surf, status_surf.get_rect(center=(SCREEN_W // 2, panel.top + 58)))
        replay_color = GRAY_UNLOCK if state == "game" else GRAY_LOCK
        setting_buttons = [
            (btn_setting_continue, "继续游戏", (70, 160, 90)),
            (btn_setting_replay, "重玩本关", replay_color),
            (btn_setting_sound, "音效：开启" if game_sound else "音效：关闭", (80, 140, 200)),
            (btn_setting_hall, "返回大厅", (200, 80, 80)),
        ]
        for btn, label, color in setting_buttons:
            pygame.draw.rect(screen, color, btn, border_radius=10)
            txt = font.render(label, True, WHITE)
            screen.blit(txt, txt.get_rect(center=btn.center))

def build_bowls(level):
    bowls = []
    uf = unlocked_foods(level)[:BOWL_COLS * BOWL_ROWS_MAX]
    total = len(uf)
    rows = (total + BOWL_COLS - 1) // BOWL_COLS
    for row in range(rows):
        in_row = min(BOWL_COLS, total - row * BOWL_COLS)
        start_x = (SCREEN_W - in_row * BOWL_COL_W) // 2
        for col in range(in_row):
            f = uf[row * BOWL_COLS + col]
            cx = int(start_x + BOWL_COL_W * (col + 0.5))
            cy = BOWL_START_Y + row * BOWL_ROW_H
            bowls.append({
                "center": (cx, cy),
                "radius": BOWL_RADIUS,
                "rect": pygame.Rect(cx - BOWL_RADIUS, cy - BOWL_RADIUS, BOWL_RADIUS * 2, BOWL_RADIUS * 2),
                "food": f,
            })
    return bowls
def can_place(base_r, base_c, food):
    for dr, dc in food["shape"]:
        r = base_r + dr
        c = base_c + dc
        if r < 0 or r >= GRILL_ROWS or c < 0 or c >= GRILL_COLS:
            return False
        if grill_grid[r][c] is not None:
            return False
    return True

def best_anchor(click_r, click_c, food):
    rows = max(dr for dr, _ in food["shape"]) + 1
    cols = max(dc for _, dc in food["shape"]) + 1
    best = None
    best_dist = float("inf")
    for br in range(0, GRILL_ROWS - rows + 1):
        for bc in range(0, GRILL_COLS - cols + 1):
            if not can_place(br, bc, food):
                continue
            center_r = br + (rows - 1) / 2
            center_c = bc + (cols - 1) / 2
            dist = (center_r - click_r) ** 2 + (center_c - click_c) ** 2
            if dist < best_dist:
                best, best_dist = (br, bc), dist
    return best

def place_food(base_r, base_c, food_data, carry=None):
    obj = {
        "food": food_data,
        "base_r": base_r,
        "base_c": base_c,
        "elapsed": 0.0,
        "phase_elapsed": 0.0,
        "over_elapsed": 0.0,
        "flipped": False,
        "need_flip": False,
        "ready": False,
        "burnt": False,
    }
    if carry:
        for k in ("elapsed", "phase_elapsed", "over_elapsed", "flipped",
                  "need_flip", "ready", "burnt"):
            if k in carry:
                obj[k] = carry[k]
    for dr, dc in food_data["shape"]:
        grill_grid[base_r + dr][base_c + dc] = obj
    return obj
def remove_food(obj):
    fd = obj["food"]
    br, bc = obj["base_r"], obj["base_c"]
    for dr, dc in fd["shape"]:
        grill_grid[br + dr][bc + dc] = None
def reset_level():
    global grill_grid, customers, hand_food, hand_drink, drink_slots, coin_list, level_money
    global next_customer_timer, time_remaining, game_pause, level_end
    global trophy_rank, trophy_text, rank_submitted, bowl_list
    global cur_max_c, cur_spawn
    cfg = level_data[now_level - 1]
    lcfg = level_cfg(now_level)
    cur_max_c = 3
    cur_spawn = lcfg["spawn"]
    time_remaining = cfg["time"]
    apply_grill_layout()
    grill_grid = [[None for _ in range(GRILL_COLS)] for _ in range(GRILL_ROWS)]
    customers = []
    hand_food = None
    hand_drink = None
    drink_slots = []
    coin_list = []
    level_money = 0
    next_customer_timer = random.uniform(*cur_spawn)
    game_pause = False
    level_end = False
    trophy_rank = 0
    trophy_text = ""
    rank_submitted = False
    bowl_list = build_bowls(now_level)
def calc_trophy(money, cfg):
    if money >= cfg["gold"]:
        return 3, "金奖杯"
    if money >= cfg["silver"]:
        return 2, "银奖杯"
    if money >= cfg["bronze"]:
        return 1, "铜奖杯"
    return 0, "未达标"
def get_max_unlock():
    for i in range(29, -1, -1):
        if level_record[i] > 0:
            return min(i + 2, 30)
    return 1


def draw_shop(page=0):
    screen.fill((235, 225, 210))
    screen.blit(font_big.render("商城", True, BLACK), (220, 25))
    back = pygame.Rect(30, 25, 100, 35)
    pygame.draw.rect(screen, (160, 80, 80), back, border_radius=6)
    screen.blit(font.render("返回大厅", True, WHITE), (42, 30))
    gold_text = font.render(f"金币：{gold}", True, BLACK)
    screen.blit(gold_text, gold_text.get_rect(topleft=(145, 32)))

    prev_btn = pygame.Rect(35, 770, 80, 45)
    next_btn = pygame.Rect(425, 770, 80, 45)
    pygame.draw.rect(screen, GRAY_UNLOCK if page > 0 else GRAY_LOCK, prev_btn, border_radius=8)
    pygame.draw.rect(screen, GRAY_UNLOCK if page < 1 else GRAY_LOCK, next_btn, border_radius=8)
    prev_text = font.render("‹", True, WHITE)
    next_text = font.render("›", True, WHITE)
    screen.blit(prev_text, prev_text.get_rect(center=prev_btn.center))
    screen.blit(next_text, next_text.get_rect(center=next_btn.center))
    page_text = font_small.render(f"{page + 1}/2", True, BLACK)
    screen.blit(page_text, page_text.get_rect(center=(SCREEN_W // 2, 792)))

    grill_cards = []
    drink_cards = []
    card_w, card_h = 380, 180
    card_x = (SCREEN_W - card_w) // 2
    grill_img_size = {1: (100, 64), 2: (128, 82), 3: (156, 96)}

    if page == 0:
        for i, g in enumerate([1, 2, 3]):
            d = GRILL_DEFS[g]
            card = pygame.Rect(card_x, 120 + i * 195, card_w, card_h)
            pygame.draw.rect(screen, WHITE, card, border_radius=14)
            gw, gh = grill_img_size[g]
            gimg = load_asset(d["asset"], w=gw, h=gh, cover=True)
            if gimg is not None:
                screen.blit(gimg, gimg.get_rect(center=(card.x + 105, card.centery)))
            price_text = font.render(f"{d['price']}金币", True, BLACK)
            screen.blit(price_text, price_text.get_rect(center=(card.x + 285, card.y + 45)))
            btn = pygame.Rect(card.x + 210, card.y + 110, 145, 42)
            if g == grill_type:
                status, color = "使用中", GRAY_UNLOCK
            elif g in owned_grills:
                status, color = "装备", GRAY_UNLOCK
            elif not grill_unlocked(g):
                status, color = f"通关第{d['unlock_level'] - 1}关", GRAY_LOCK
            elif gold < d["price"]:
                status, color = "金币不足", GRAY_LOCK
            else:
                status, color = "购买", PURPLE_SHOP
            pygame.draw.rect(screen, color, btn, border_radius=8)
            screen.blit(font_small.render(status, True, WHITE),
                        font_small.render(status, True, WHITE).get_rect(center=btn.center))
            grill_cards.append((btn, g))
    else:
        drink_names = ["可乐", "橙汁", "牛奶"]
        for i, name in enumerate(drink_names):
            d = DRINKS[name]
            card = pygame.Rect(card_x, 120 + i * 195, card_w, card_h)
            pygame.draw.rect(screen, WHITE, card, border_radius=14)
            bimg = load_asset(d["bottle"], h=100)
            if bimg is not None:
                screen.blit(bimg, bimg.get_rect(center=(card.x + 105, card.centery)))
            price_text = font.render(f"{d['price']}金币", True, BLACK)
            screen.blit(price_text, price_text.get_rect(center=(card.x + 285, card.y + 40)))
            hold_text = font_small.render(f"持有：{drink_inventory[name]}", True, BLACK)
            screen.blit(hold_text, hold_text.get_rect(center=(card.x + 285, card.y + 80)))
            btn = pygame.Rect(card.x + 210, card.y + 110, 145, 42)
            if gold < d["price"]:
                status, color = "金币不足", GRAY_LOCK
            else:
                status, color = "购买", PURPLE_SHOP
            pygame.draw.rect(screen, color, btn, border_radius=8)
            screen.blit(font_small.render(status, True, WHITE),
                        font_small.render(status, True, WHITE).get_rect(center=btn.center))
            drink_cards.append((btn, name))

    return back, prev_btn, next_btn, grill_cards, drink_cards

HOME_ASSETS = {
    0: "主页/主页_初始.png",
    1: "主页/主页_排行榜.png",
    2: "主页/主页_开始.png",
    3: "主页/主页_商城.png",
}

def draw_hall(focus=0):
    bg = load_asset(HOME_ASSETS.get(focus, HOME_ASSETS[0]), w=SCREEN_W, h=SCREEN_H)
    if bg is not None:
        screen.blit(bg, (0, 0))
    else:
        screen.fill((220, 200, 160))
    rank_btn = pygame.Rect(10, 500, 165, 230)
    level_btn = pygame.Rect(188, 500, 165, 230)
    shop_btn = pygame.Rect(365, 500, 165, 230)
    if bg is None:
        for btn, label, color in [
            (rank_btn, "排行榜", PURPLE_SHOP),
            (level_btn, "开始游戏", GRAY_UNLOCK),
            (shop_btn, "商城", (160, 120, 180)),
        ]:
            pygame.draw.rect(screen, color, btn, border_radius=16)
            screen.blit(font_big.render(label, True, WHITE),
                        font_big.render(label, True, WHITE).get_rect(center=btn.center))
    return rank_btn, level_btn, shop_btn

def draw_rank():
    screen.fill((210, 220, 235))
    back = pygame.Rect(30, 30, 100, 35)
    pygame.draw.rect(screen, (160, 80, 80), back, border_radius=6)
    screen.blit(font.render("返回", True, WHITE), (42, 35))
    title = font_big.render("排行榜", True, BLACK)
    screen.blit(title, title.get_rect(center=(SCREEN_W // 2, 60)))
    for i, (score, name) in enumerate(rank_list[:10]):
        y = 125 + i * 62
        medal = YELLOW_GOLD if i == 0 else (205, 205, 210) if i == 1 else (190, 120, 70) if i == 2 else WHITE
        row = pygame.Rect(70, y, 400, 50)
        pygame.draw.rect(screen, medal, row, border_radius=10)
        row_text = font.render(f"{i + 1}. {name}    {score}", True, BLACK if i < 3 else BLACK)
        screen.blit(row_text, row_text.get_rect(center=row.center))
    return back

def draw_level_select():
    screen.fill((200, 210, 230))
    screen.blit(font_big.render("选择关卡", True, BLACK), (170, 40))
    btn_back = pygame.Rect(30, 30, 80, 35)
    pygame.draw.rect(screen, (160, 80, 80), btn_back, border_radius=6)
    screen.blit(font.render("返回", True, WHITE), (45, 35))
    max_unlock = get_max_unlock()
    btns = []
    for i in range(30):
        lv = i + 1
        r, c = i // 5, i % 5
        bx, by = 40 + c * 90, 100 + r * 90
        b = pygame.Rect(bx, by, 75, 75)
        rec = level_record[i]
        if lv <= max_unlock:
            if rec == 3:
                medal_color, ttext = YELLOW_GOLD, "金"
            elif rec == 2:
                medal_color, ttext = (205, 205, 210), "银"
            elif rec == 1:
                medal_color, ttext = (190, 120, 70), "铜"
            else:
                medal_color, ttext = GRAY_UNLOCK, str(lv)
            pygame.draw.rect(screen, medal_color, b, border_radius=8)
        else:
            pygame.draw.rect(screen, GRAY_LOCK, b, border_radius=8)
            ttext = "锁"
        text_color = BLACK if lv <= max_unlock and rec in (1, 2, 3) else WHITE
        screen.blit(font_big.render(ttext, True, text_color), (bx + 18, by + 20))
        btns.append((b, lv))
    return btn_back, btns

reset_level()
write_audio_debug("启动")
while True:
    dt = clock.tick(FPS)
    dt_sec = dt / 1000
    screen.fill((255, 255, 255, 255))
    play_bgm()
    if state == "hall":
        rank_btn, level_btn, shop_btn = draw_hall(home_focus)
        draw_setting_ui(dt_sec)
        for event in get_events():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEMOTION:
                mx, my = event.pos
                if rank_btn.collidepoint(mx, my):
                    home_focus = 1
                elif level_btn.collidepoint(mx, my):
                    home_focus = 2
                elif shop_btn.collidepoint(mx, my):
                    home_focus = 3
                else:
                    home_focus = 0
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = mouse_pos()
                home_focus = 0
                if show_setting:
                    handle_setting_click(mx, my)
                    continue
                if setting_btn_rect.collidepoint(mx, my):
                    open_setting()
                    continue
                if rank_btn.collidepoint(mx, my):
                    play_sound("click")
                    state = "rank"
                elif level_btn.collidepoint(mx, my):
                    play_sound("click")
                    state = "level_select"
                elif shop_btn.collidepoint(mx, my):
                    play_sound("click")
                    state = "shop"
        present()
        continue
    if state == "rank":
        rank_back = draw_rank()
        draw_setting_ui(dt_sec)
        for event in get_events():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = mouse_pos()
                if show_setting:
                    handle_setting_click(mx, my)
                    continue
                if setting_btn_rect.collidepoint(mx, my):
                    open_setting()
                    continue
                if rank_back.collidepoint(mx, my):
                    play_sound("click")
                    state = "hall"
        present()
        continue
    if state == "level_select":
        btn_back, level_buttons = draw_level_select()
        draw_setting_ui(dt_sec)
        max_unlock = get_max_unlock()
        for event in get_events():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = mouse_pos()
                if show_setting:
                    handle_setting_click(mx, my)
                    continue
                if setting_btn_rect.collidepoint(mx, my):
                    open_setting()
                    continue
                if btn_back.collidepoint(mx, my):
                    play_sound("click")
                    state = "hall"
                for rect, lv in level_buttons:
                    if rect.collidepoint(mx, my) and lv <= max_unlock:
                        play_sound("click")
                        now_level = lv
                        reset_level()
                        state = "game"
        present()
        continue
    if state == "shop":
        shop_back, shop_prev, shop_next, shop_grills, shop_drinks = draw_shop(shop_page)
        draw_setting_ui(dt_sec)
        for event in get_events():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = mouse_pos()
                if show_setting:
                    handle_setting_click(mx, my)
                    continue
                if setting_btn_rect.collidepoint(mx, my):
                    open_setting()
                    continue
                if shop_back.collidepoint(mx, my):
                    play_sound("click")
                    state = "hall"
                elif shop_prev.collidepoint(mx, my) and shop_page > 0:
                    play_sound("click")
                    shop_page -= 1
                elif shop_next.collidepoint(mx, my) and shop_page < 1:
                    play_sound("click")
                    shop_page += 1
                else:
                    for btn, g in shop_grills:
                        if btn.collidepoint(mx, my):
                            d = GRILL_DEFS[g]
                            if g in owned_grills:
                                play_sound("click")
                                grill_type = g
                                save_game()
                                state = "hall"
                            elif grill_unlocked(g) and gold >= d["price"]:
                                play_sound("purchase")
                                gold -= d["price"]
                                owned_grills.append(g)
                                grill_type = g
                                save_game()
                                state = "hall"
                    for btn, name in shop_drinks:
                        if btn.collidepoint(mx, my):
                            d = DRINKS[name]
                            if gold >= d["price"]:
                                play_sound("purchase")
                                gold -= d["price"]
                                drink_inventory[name] += 1
                                save_game()
        present()
        continue
    lv_cfg = level_data[now_level - 1]
    play_bgm()
    if not game_pause and not level_end:
        time_remaining -= dt_sec
        if time_remaining <= 0:
            time_remaining = 0
            level_end = True
            for coin in coin_list:
                level_money += coin.value
            coin_list = []
            trophy_rank, trophy_text = calc_trophy(level_money, lv_cfg)
            if trophy_rank > level_record[now_level - 1]:
                level_record[now_level - 1] = trophy_rank
            gold += level_money
            if not rank_submitted and trophy_rank > 0:
                rank_list.append((level_money, "瓜瓜"))
                rank_list.sort(key=lambda x: x[0], reverse=True)
                rank_list = rank_list[:10]
                rank_submitted = True
            save_game()
            play_sound("win" if trophy_rank > 0 else "fail", 0.6)
        if len(customers) < cur_max_c:
            next_customer_timer -= dt_sec
            if next_customer_timer <= 0:
                used_x = {c.x for c in customers}
                used_cids = {c.cid for c in customers}
                for pos in customer_positions:
                    if pos["x"] not in used_x:
                        cust = Customer(pos["x"], pos["y"], now_level)
                        available_cids = [cid for cid in customer_pool(now_level) if cid not in used_cids]
                        if available_cids:
                            cust.cid = random.choice(available_cids)
                        used_cids.add(cust.cid)
                        customers.append(cust)
                        break
                next_customer_timer = random.uniform(*cur_spawn)
        new_custs = []
        for c in customers:
            c.update(dt)
            if not c.leave:
                new_custs.append(c)
        customers = new_custs
    bg_img = load_asset(level_background(now_level))
    if bg_img is not None:
        scale = SCREEN_W / bg_img.get_width()
        bw = SCREEN_W
        bh = max(BG_H, int(bg_img.get_height() * scale))
        bg_img = pygame.transform.smoothscale(bg_img, (bw, bh))
        src_y = max(0, bh - BG_H)
        screen.blit(bg_img, (0, 0), pygame.Rect(0, src_y, bw, BG_H))
    else:
        pygame.draw.rect(screen, (200, 175, 140), [0, 0, SCREEN_W, BG_H])
    for c in customers:
        c.draw_bubble(screen)
    for c in customers:
        c.draw_body(screen)
    table_img = load_asset(level_table_asset(now_level))
    if table_img is not None:
        scale = max(SCREEN_W / table_img.get_width(), (SCREEN_H - TABLE_Y) / table_img.get_height())
        tw = max(1, int(table_img.get_width() * scale))
        th = max(1, int(table_img.get_height() * scale))
        table_img = pygame.transform.smoothscale(table_img, (tw, th))
        tx = max(0, (tw - SCREEN_W) // 2)
        screen.blit(table_img, (0, TABLE_Y), pygame.Rect(tx, 0, SCREEN_W, SCREEN_H - TABLE_Y))
    else:
        pygame.draw.rect(screen, COLOR_FLOOR, [0, TABLE_Y, SCREEN_W, SCREEN_H - TABLE_Y])
    bar_base_y = OFFSET_HUD
    pygame.draw.rect(screen, COLOR_TOP_BAR, [0, bar_base_y, SCREEN_W, 56])
    if level_money < lv_cfg["bronze"]:
        target_text = f"目标 铜 {lv_cfg['bronze']}"
    elif level_money < lv_cfg["silver"]:
        target_text = f"目标 银 {lv_cfg['silver']}"
    else:
        target_text = f"目标 金 {lv_cfg['gold']}"
    screen.blit(font_small.render(target_text, True, WHITE), (55, bar_base_y + 8))
    screen.blit(font_small.render(f"本局收入：{level_money}", True, (255, 235, 150)), (55, bar_base_y + 30))
    bar_x, bar_y, bar_w, bar_h = 205, bar_base_y + 20, 180, 16
    pygame.draw.rect(screen, (40, 40, 40), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
    progress = max(0.0, min(1.0, time_remaining / lv_cfg["time"]))
    fill_w = bar_w * progress
    pygame.draw.rect(screen, ORANGE, (bar_x, bar_y, fill_w, bar_h), border_radius=6)
    draw_alarm_clock(screen, bar_x - 18, bar_y + 8, vibrate=progress < 0.2)
    for c in customers:
        c.draw_hearts(screen)
    drink_slots = []
    dx = 350
    for name, count in drink_inventory.items():
        if count > 0:
            bimg = load_asset(DRINKS[name]["bottle"], h=62)
            if bimg is not None:
                rect = bimg.get_rect(center=(dx, 295))
                screen.blit(bimg, rect)
                screen.blit(font_small.render(str(count), True, BLACK), (rect.right - 12, rect.top - 4))
                drink_slots.append((rect, name))
                dx += 58
    asset_x = grill_x - GRILL_PAD_X
    asset_y = grill_y - GRILL_PAD_Y
    asset_w = grill_w + GRILL_PAD_X * 2
    asset_h = grill_h + GRILL_PAD_Y * 2
    grill_img = load_asset(GRILL_DEFS[grill_type]["asset"], w=asset_w, h=asset_h, cover=True)
    if grill_img is not None:
        screen.blit(grill_img, (asset_x, asset_y))
    else:
        pygame.draw.rect(screen, COLOR_GRILL_BG, (grill_x, grill_y, grill_w, grill_h), border_radius=12)
        for fx in range(GRILL_COLS):
            for fy in range(GRILL_ROWS):
                cx = grill_x + fx * CELL_SIZE + CELL_SIZE // 2
                cy = grill_y + fy * CELL_SIZE + CELL_SIZE // 2
                pygame.draw.circle(screen, COLOR_FIRE, (cx, cy), 16)
                pygame.draw.circle(screen, (255, 180, 60), (cx, cy), 9)
    drawn = set()
    for r in range(GRILL_ROWS):
        for c in range(GRILL_COLS):
            obj = grill_grid[r][c]
            if obj is None or id(obj) in drawn:
                continue
            drawn.add(id(obj))
            st = obj["food"]["single_time"]
            if not game_pause and not level_end and not obj["burnt"]:
                obj["elapsed"] += dt_sec
                if obj["flipped"]:
                    obj["phase_elapsed"] += dt_sec
                if obj["need_flip"] or obj["ready"]:
                    obj["over_elapsed"] += dt_sec
            if not obj["flipped"]:
                if obj["elapsed"] >= st:
                    obj["need_flip"] = True
                if obj["need_flip"] and obj["over_elapsed"] >= 6:
                    obj["burnt"] = True
            else:
                if obj["phase_elapsed"] >= st:
                    obj["ready"] = True
                if obj["ready"] and obj["over_elapsed"] >= 10:
                    obj["burnt"] = True
            if obj["need_flip"] and not obj.get("flip_sound"):
                obj["flip_sound"] = True
                play_sound("flip")
            if obj["ready"] and not obj.get("ready_sound"):
                obj["ready_sound"] = True
                play_sound("ready")
            br, bc = obj["base_r"], obj["base_c"]
            shape = obj["food"]["shape"]
            cols = max(dc for _, dc in shape) + 1
            rows = max(dr for dr, _ in shape) + 1
            food_w = int(cols * CELL_SIZE * 0.72)
            food_h = int(rows * CELL_SIZE * 0.72)
            slot_cx = grill_x + bc * CELL_SIZE + cols * CELL_SIZE // 2
            slot_cy = grill_y + br * CELL_SIZE + rows * CELL_SIZE // 2
            stage = food_stage(obj)
            stage_img = load_food_drawable(obj["food"]["name"], stage, w=food_w, h=food_h, burnt=obj["burnt"])
            if stage_img is not None:
                if obj["flipped"]:
                    stage_img = transform_flip(stage_img, FOOD_FLIP[obj["food"]["name"]])
                stage_rect = stage_img.get_rect(center=(slot_cx, slot_cy))
                screen.blit(stage_img, stage_rect)
            else:
                pygame.draw.circle(screen, obj["food"]["color"],
                                   (slot_cx, slot_cy), CELL_SIZE // 3)
            gx0 = grill_x + bc * CELL_SIZE
            gy0 = grill_y + br * CELL_SIZE
            if obj["need_flip"] and not obj["flipped"] and not obj["burnt"]:
                screen.blit(font_big.render("翻面", True, WHITE), (gx0 + 8, gy0 + 5))
            if obj["ready"] and not obj["burnt"]:
                screen.blit(font.render("烤好", True, (0, 255, 0)), (gx0 + 8, gy0 + 5))
    for coin in coin_list:
        coin.draw(screen)
    pygame.draw.rect(screen, (120, 120, 120), trash_rect, border_radius=12)
    pygame.draw.rect(screen, (85, 85, 85), trash_rect, 3, border_radius=12)
    trash_text = font.render("垃圾桶", True, WHITE)
    screen.blit(trash_text, trash_text.get_rect(center=(trash_rect.centerx, trash_rect.centery - 8)))
    hint_text = font_small.render("丢食材", True, (210, 210, 210))
    screen.blit(hint_text, hint_text.get_rect(center=(trash_rect.centerx, trash_rect.centery + 16)))
    for bowl in bowl_list:
        f = bowl["food"]
        cx, cy = bowl["center"]
        r = bowl["radius"]
        food_img = load_asset(FOOD_ASSET[f["name"]], w=r * 2)
        if food_img is not None:
            screen.blit(food_img, food_img.get_rect(center=(cx, cy)))
        else:
            pygame.draw.circle(screen, (232, 228, 220), (cx, cy), r)
            pygame.draw.circle(screen, (120, 105, 90), (cx, cy), r, 3)
            pygame.draw.circle(screen, f["color"], (cx, cy), r - 12)
    if hand_drink is not None:
        mx, my = mouse_pos()
        cup_img = load_asset(DRINKS[hand_drink]["cup"], h=64)
        if cup_img is not None:
            screen.blit(cup_img, cup_img.get_rect(center=(mx, my)))
    if hand_food is not None:
        mx, my = mouse_pos()
        held = hand_food["food"]
        held_stage = "烤糊" if hand_food["burnt"] else ("全熟" if hand_food.get("ready") else "全生")
        held_img = load_food_drawable(held["name"], held_stage, w=64, h=56, burnt=hand_food["burnt"])
        if held_img is not None:
            screen.blit(held_img, held_img.get_rect(center=(mx, my)))
        else:
            held_color = BURNT if hand_food["burnt"] else held["color"]
            pygame.draw.circle(screen, held_color, (mx, my), 22)
        screen.blit(font.render(held["name"], True, BLACK), (mx - 25, my - 40))
    draw_setting_ui(dt_sec)
    btn_replay = pygame.Rect(100, 430, 110, 40)
    btn_next = pygame.Rect(220, 430, 110, 40)
    btn_back_hall = pygame.Rect(100, 485, 230, 40)
    if level_end:
        end_surf = pygame.Surface((360, 220))
        end_surf.set_alpha(220)
        end_surf.fill((30, 30, 30))
        screen.blit(end_surf, (90, 300))
        screen.blit(font_big.render(trophy_text, True, WHITE), (140, 330))
        screen.blit(font.render(f"收入：{level_money}", True, WHITE), (140, 380))
        if trophy_rank > 0:
            next_color = (70, 180, 90) if now_level < 30 else (150,150,150)
            pygame.draw.rect(screen, next_color, btn_next, border_radius=8)
            screen.blit(font.render("下一关", True, WHITE), (240,435))
            pygame.draw.rect(screen, (120,120,180), btn_back_hall, border_radius=8)
            screen.blit(font.render("返回大厅", True, WHITE), (165,490))
        else:
            pygame.draw.rect(screen, (180,80,80), btn_replay, border_radius=8)
            screen.blit(font.render("重玩本关", True, WHITE), (115,435))
            pygame.draw.rect(screen, (120,120,180), btn_back_hall, border_radius=8)
            screen.blit(font.render("返回大厅", True, WHITE), (165,490))
    for event in get_events():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = mouse_pos()
            if show_setting:
                handle_setting_click(mx, my)
                continue
            if setting_btn_rect.collidepoint(mx, my):
                open_setting()
                game_pause = True
                continue
            if level_end:
                if trophy_rank > 0:
                    if btn_next.collidepoint(mx,my) and now_level < 30:
                        now_level += 1
                        reset_level()
                    if btn_back_hall.collidepoint(mx,my):
                        state = "hall"
                else:
                    if btn_replay.collidepoint(mx,my):
                        reset_level()
                    if btn_back_hall.collidepoint(mx,my):
                        state = "hall"
                continue
            if game_pause:
                continue
            new_coins = []
            for coin in coin_list:
                if coin.check_click(mx, my):
                    level_money += coin.value
                else:
                    new_coins.append(coin)
            coin_list = new_coins
            if trash_rect.collidepoint(mx, my) and hand_food is not None:
                play_sound("trash")
                hand_food = None
            if hand_drink is None:
                for rect, name in drink_slots:
                    if rect.collidepoint(mx, my) and drink_inventory[name] > 0:
                        hand_drink = name
                        break
            if hand_drink is not None:
                for cust in customers:
                    if cust.check_click(mx, my):
                        d = DRINKS[hand_drink]
                        cust.hearts = min(cust.max_hearts, cust.hearts + d["hearts"])
                        if cust.state == "angry_wait":
                            cust.state = "normal"
                        drink_inventory[hand_drink] -= 1
                        cust.state = "happy"
                        cust.happy_timer = 0.9
                        hand_drink = None
                        break
                continue
            for bowl in bowl_list:
                if bowl["rect"].collidepoint(mx, my):
                    if hand_food is None:
                        hand_food = {"food": bowl["food"], "ready": False, "burnt": False, "started": False}
                        play_sound("pickup", 0.5)
                    elif not hand_food.get("started", False):
                        hand_food = None
                    break
            if hand_food is not None and hand_drink is None:
                for idx, cust in enumerate(customers):
                    if cust.state != "happy" and cust.check_click(mx, my):
                        if (hand_food["food"]["name"] == cust.order["name"]
                                and hand_food["ready"] and not hand_food["burnt"]):
                            coin_list.append(Coin(cust.x, cust.y + 80, cust.order["profit"]))
                            play_sound("cash", 0.6)
                            cust.state = "happy"
                            cust.happy_timer = 0.9
                            cust.hearts = cust.max_hearts
                            hand_food = None
                        break
            for r in range(GRILL_ROWS):
                for c in range(GRILL_COLS):
                    gx = grill_x + c * CELL_SIZE
                    gy = grill_y + r * CELL_SIZE
                    rect = pygame.Rect(gx, gy, CELL_SIZE, CELL_SIZE)
                    if rect.collidepoint(mx, my):
                        obj = grill_grid[r][c]
                        if obj is not None:
                            if obj["need_flip"] and not obj["flipped"] and not obj["burnt"]:
                                obj["flipped"] = True
                                obj["need_flip"] = False
                                obj["ready"] = False
                                obj["elapsed"] = 0
                                obj["phase_elapsed"] = 0
                                obj["over_elapsed"] = 0
                            else:
                                hand_food = {
                                    "food": obj["food"],
                                    "ready": obj["ready"],
                                    "burnt": obj["burnt"],
                                    "flipped": obj["flipped"],
                                    "need_flip": obj["need_flip"],
                                    "elapsed": obj["elapsed"],
                                    "phase_elapsed": obj["phase_elapsed"],
                                    "over_elapsed": obj["over_elapsed"],
                                    "started": True,
                                }
                                remove_food(obj)
                                play_sound("pickup", 0.5)
                        elif hand_food is not None:
                                    food_data = hand_food["food"]
                                    anchor = best_anchor(r, c, food_data)
                                    if anchor is not None:
                                        place_food(anchor[0], anchor[1], food_data, hand_food)
                                        play_sound("place", 0.5)
                                        play_sound("grill", 0.5)
                                        play_sound("sizzle", 0.5)
                                        play_sound("fry", 0.5)
                                        hand_food = None
                        break
    present()
