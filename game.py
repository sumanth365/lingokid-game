"""
Rainbow Rally — a colorful learn-and-race game for little kids.
Needs: pip install pygame edge-tts pyttsx3
Speaks each question in Indian English, then Telangana Telugu.
"""

import array
import asyncio
import hashlib
import json
import math
import os
import queue
import random
import sys
import tempfile
import threading

import pygame

# ---------------------------------------------------------------------------
# Window & palette
# ---------------------------------------------------------------------------
W, H = 1280, 720
FPS = 60

SKY_TOP = (135, 206, 250)
SKY_BOT = (186, 230, 255)
GRASS = (120, 200, 110)
GRASS_DARK = (86, 170, 90)
TRACK = (255, 236, 179)
CARD = (255, 255, 255)
INK = (45, 42, 70)
INK_SOFT = (90, 86, 120)
WHITE = (255, 255, 255)
GOLD = (255, 196, 60)
CORAL = (255, 107, 129)
MINT = (72, 207, 173)
SUN = (255, 196, 61)
LAVENDER = (167, 139, 250)
SKY_BTN = (96, 165, 250)
PEACH = (255, 183, 148)
BUBBLE = (255, 255, 255)

PALETTE_BTNS = [
    (255, 107, 129),
    (96, 165, 250),
    (72, 207, 173),
    (255, 196, 61),
    (167, 139, 250),
]


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def round_rect(surf, color, rect, radius=18, width=0):
    pygame.draw.rect(surf, color, rect, width=width, border_radius=radius)


def shadow_rect(surf, rect, radius=18, offset=6, alpha=40):
    s = pygame.Surface((rect.w + 12, rect.h + 12), pygame.SRCALPHA)
    pygame.draw.rect(s, (40, 30, 60, alpha), s.get_rect(), border_radius=radius)
    surf.blit(s, (rect.x + offset - 6, rect.y + offset - 6))


def star_points(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def draw_text(surf, font, text, color, center=None, topleft=None, midleft=None):
    img = font.render(str(text), True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    elif midleft:
        rect.midleft = midleft
    surf.blit(img, rect)
    return rect


CHARACTERS = [
    {"id": "pip", "name": "Pip", "title": "the Cat", "title_te": "పిల్లి", "color": (255, 164, 92), "accent": (255, 214, 170)},
    {"id": "buddy", "name": "Buddy", "title": "the Pup", "title_te": "కుక్క పిల్ల", "color": (210, 150, 90), "accent": (245, 220, 190)},
    {"id": "luna", "name": "Luna", "title": "the Bunny", "title_te": "కుందేలు", "color": (245, 210, 230), "accent": (255, 240, 248)},
    {"id": "spark", "name": "Spark", "title": "the Unicorn", "title_te": "యూనికార్న్", "color": (230, 220, 255), "accent": (255, 255, 255)},
]


def draw_character(surf, kind, x, y, scale=1.0, t=0.0, celebrate=False):
    bob = math.sin(t * 6 + x * 0.01) * 4 * scale
    hop = abs(math.sin(t * 10)) * 10 * scale if celebrate else 0
    y = y - bob - hop
    s = scale
    body = next(c for c in CHARACTERS if c["id"] == kind)
    main, light = body["color"], body["accent"]
    pygame.draw.ellipse(surf, (40, 60, 50), (x - 22 * s, y + 6 * s, 44 * s, 12 * s))
    pygame.draw.ellipse(surf, main, (x - 22 * s, y - 38 * s, 44 * s, 36 * s))
    pygame.draw.ellipse(surf, light, (x - 10 * s, y - 28 * s, 20 * s, 16 * s))
    step = math.sin(t * 9 + x * 0.02) * 5 * s
    pygame.draw.ellipse(surf, main, (x - 16 * s, y - 10 * s + step, 12 * s, 16 * s))
    pygame.draw.ellipse(surf, main, (x + 4 * s, y - 10 * s - step, 12 * s, 16 * s))
    hx, hy = x, y - 52 * s
    pygame.draw.circle(surf, main, (int(hx), int(hy)), int(22 * s))
    if kind == "pip":
        pygame.draw.polygon(surf, main, [(hx - 18 * s, hy - 8 * s), (hx - 8 * s, hy - 28 * s), (hx - 2 * s, hy - 10 * s)])
        pygame.draw.polygon(surf, main, [(hx + 18 * s, hy - 8 * s), (hx + 8 * s, hy - 28 * s), (hx + 2 * s, hy - 10 * s)])
        pygame.draw.polygon(surf, (255, 180, 200), [(hx - 14 * s, hy - 10 * s), (hx - 9 * s, hy - 20 * s), (hx - 6 * s, hy - 10 * s)])
        pygame.draw.polygon(surf, (255, 180, 200), [(hx + 14 * s, hy - 10 * s), (hx + 9 * s, hy - 20 * s), (hx + 6 * s, hy - 10 * s)])
    elif kind == "buddy":
        pygame.draw.ellipse(surf, (160, 100, 60), (hx - 28 * s, hy - 6 * s, 16 * s, 26 * s))
        pygame.draw.ellipse(surf, (160, 100, 60), (hx + 12 * s, hy - 6 * s, 16 * s, 26 * s))
    elif kind == "luna":
        pygame.draw.ellipse(surf, main, (hx - 16 * s, hy - 40 * s, 12 * s, 32 * s))
        pygame.draw.ellipse(surf, main, (hx + 4 * s, hy - 40 * s, 12 * s, 32 * s))
        pygame.draw.ellipse(surf, (255, 180, 200), (hx - 13 * s, hy - 34 * s, 6 * s, 18 * s))
        pygame.draw.ellipse(surf, (255, 180, 200), (hx + 7 * s, hy - 34 * s, 6 * s, 18 * s))
    elif kind == "spark":
        pygame.draw.polygon(surf, (255, 210, 80), [(hx, hy - 38 * s), (hx - 7 * s, hy - 18 * s), (hx + 7 * s, hy - 18 * s)])
        pygame.draw.circle(surf, (255, 120, 180), (int(hx), int(hy - 38 * s)), int(4 * s))
    blink = (int(t * 2) % 7 == 0) and ((t * 10) % 1 < 0.18)
    eye_h = 2 * s if blink else 7 * s
    pygame.draw.ellipse(surf, INK, (hx - 10 * s, hy - 4 * s, 7 * s, eye_h))
    pygame.draw.ellipse(surf, INK, (hx + 3 * s, hy - 4 * s, 7 * s, eye_h))
    if not blink:
        pygame.draw.circle(surf, WHITE, (int(hx - 7 * s), int(hy - 2 * s)), int(2 * s))
        pygame.draw.circle(surf, WHITE, (int(hx + 6 * s), int(hy - 2 * s)), int(2 * s))
    pygame.draw.arc(surf, INK, (hx - 8 * s, hy + 2 * s, 16 * s, 10 * s), math.pi, 2 * math.pi, 2)
    pygame.draw.circle(surf, (255, 150, 160), (int(hx - 14 * s), int(hy + 6 * s)), int(4 * s))
    pygame.draw.circle(surf, (255, 150, 160), (int(hx + 14 * s), int(hy + 6 * s)), int(4 * s))


def draw_apple(surf, x, y, s):
    pygame.draw.circle(surf, (232, 72, 85), (x, y), int(s))
    pygame.draw.circle(surf, (255, 130, 130), (x - int(s * 0.3), y - int(s * 0.25)), int(s * 0.28))
    pygame.draw.line(surf, (110, 70, 40), (x, y - s), (x, y - s * 1.4), 3)
    pygame.draw.ellipse(surf, (80, 180, 90), (x, y - s * 1.55, s * 0.7, s * 0.4))


def draw_banana(surf, x, y, s):
    pygame.draw.arc(surf, (250, 210, 50), (x - s, y - s, s * 2.2, s * 2.2), 0.2, 2.4, int(s * 0.55))
    pygame.draw.arc(surf, (230, 180, 30), (x - s, y - s, s * 2.2, s * 2.2), 0.2, 2.4, 3)


def draw_berry(surf, x, y, s):
    pygame.draw.circle(surf, (230, 50, 90), (x, y), int(s * 0.9))
    pygame.draw.circle(surf, (255, 120, 150), (x - int(s * 0.25), y - int(s * 0.2)), int(s * 0.25))
    pygame.draw.polygon(surf, (70, 170, 80), [(x, y - s * 1.1), (x - s * 0.35, y - s * 0.6), (x + s * 0.35, y - s * 0.6)])


def draw_balloon(surf, x, y, s, color):
    pygame.draw.ellipse(surf, color, (x - s, y - s * 1.3, s * 2, s * 2.4))
    pygame.draw.circle(surf, WHITE, (x - int(s * 0.35), y - int(s * 0.4)), int(s * 0.25))
    pygame.draw.line(surf, INK_SOFT, (x, y + s * 1.1), (x, y + s * 2.2), 2)
    pygame.draw.polygon(surf, color, [(x, y + s * 1.05), (x - 5, y + s * 1.35), (x + 5, y + s * 1.35)])


def draw_shape(surf, kind, x, y, s, color):
    if kind == "circle":
        pygame.draw.circle(surf, color, (x, y), int(s))
        pygame.draw.circle(surf, WHITE, (x, y), int(s), 3)
    elif kind == "square":
        pygame.draw.rect(surf, color, (x - s, y - s, s * 2, s * 2), border_radius=6)
    elif kind == "triangle":
        pygame.draw.polygon(surf, color, [(x, y - s), (x - s, y + s), (x + s, y + s)])
    else:
        pygame.draw.polygon(surf, color, star_points(x, y, s, s * 0.45))


ITEM_DRAW = {
    "apple": lambda s, x, y, sz: draw_apple(s, x, y, sz),
    "banana": lambda s, x, y, sz: draw_banana(s, x, y, sz),
    "berry": lambda s, x, y, sz: draw_berry(s, x, y, sz),
}


def _tone(freq, ms, volume=0.28, decay=True):
    rate = 22050
    n = int(rate * ms / 1000)
    buf = array.array("h")
    for i in range(n):
        env = (1 - i / n) ** 0.6 if decay else 1.0
        env *= min(1.0, i / 180)
        buf.append(int(volume * env * 32767 * math.sin(2 * math.pi * freq * i / rate)))
    return pygame.mixer.Sound(buffer=buf)


def make_sounds():
    return {
        "click": _tone(660, 80, 0.18),
        "yes": _tone(523, 90, 0.22),
        "yes2": _tone(784, 140, 0.22),
        "no": _tone(196, 180, 0.16),
        "star": _tone(880, 120, 0.2),
        "win": _tone(523, 400, 0.22),
        "whoosh": _tone(320, 90, 0.12),
        "click": _tone(660, 80, 0.18),
        "hint": _tone(740, 110, 0.16),
    }


# ---------------------------------------------------------------------------
# Voice: Indian English, then Telangana Telugu
# ---------------------------------------------------------------------------
VOICE_EN = "en-IN-NeerjaNeural"
VOICE_TE = "te-IN-ShrutiNeural"
VOICE_CACHE = os.path.join(tempfile.gettempdir(), "rainbow_rally_voice")

TE_NUM = {
    0: ("సున్నా", "sunna"),
    1: ("ఒకటి", "okati"),
    2: ("రెండు", "rendu"),
    3: ("మూడు", "moodu"),
    4: ("నాలుగు", "naalugu"),
    5: ("ఐదు", "aidu"),
    6: ("ఆరు", "aaru"),
    7: ("ఏడు", "yedu"),
    8: ("ఎనిమిది", "enimidi"),
    9: ("తొమ్మిది", "tommidi"),
    10: ("పది", "padi"),
    11: ("పదకొండు", "padakondu"),
    12: ("పన్నెండు", "pannendu"),
}
TE_ITEM = {
    "apple": ("యాపిల్స్", "apples"),
    "banana": ("బనానాలు", "bananalu"),
    "berry": ("బెర్రీస్", "berries"),
}
TE_SHAPE = {
    "circle": ("సర్కిల్స్", "circles"),
    "square": ("స్క్వేర్స్", "squares"),
    "star": ("చుక్కలు", "chukkalu"),
}
TE_COLOR = {
    "RED": ("ఎరుపు", "erupu"),
    "BLUE": ("నీలం", "neelam"),
    "YELLOW": ("పసుపు", "pasupu"),
    "GREEN": ("పచ్చ", "paccha"),
}


def te_num(n):
    n = int(n) if str(n).isdigit() else n
    return TE_NUM.get(n, (str(n), str(n)))


def _telugu_ok(font):
    """True if the font really draws Telugu, not empty tofu boxes."""
    try:
        surf = font.render("తెలుగు", True, (0, 0, 0), (255, 255, 255))
    except pygame.error:
        return False
    if surf.get_width() < 20:
        return False
    ink = 0
    w, h = surf.get_size()
    px = pygame.PixelArray(surf)
    white = surf.map_rgb((255, 255, 255))
    for x in range(2, w - 2, 2):
        for y in range(2, h - 2, 2):
            if px[x, y] != white:
                ink += 1
    del px
    return ink > 40


def load_te_font(size, bold=False):
    """Load a real Telugu TTF from Windows Fonts. Returns (font, works)."""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    folder = os.path.join(windir, "Fonts")
    files = (
        "Nirmala.ttf",
        "NirmalaS.ttf",
        "nirmala.ttf",
        "Nirmala.ttc",
        "Gautami.ttf",
        "gautami.ttf",
        "Gautami.ttc",
    )
    for name in files:
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        try:
            font = pygame.font.Font(path, size)
            if _telugu_ok(font):
                return font, True
        except (pygame.error, OSError):
            continue
    try:
        for name in pygame.font.get_fonts():
            if any(k in name for k in ("nirmala", "gautami", "telugu")):
                font = pygame.font.SysFont(name, size, bold=bold)
                if _telugu_ok(font):
                    return font, True
    except pygame.error:
        pass
    return pygame.font.SysFont("segoeui", size, bold=bold), False


PROGRESS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rally_progress.json")


def _load_progress():
    try:
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return {"stars": int(data.get("stars", 0)), "races": int(data.get("races", 0))}
    except (OSError, ValueError, TypeError):
        return {"stars": 0, "races": 0}


def _save_progress(data):
    try:
        with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass


class Commentator:
    def __init__(self):
        os.makedirs(VOICE_CACHE, exist_ok=True)
        self.gen = 0
        self.muted = False
        self.playlist = []
        self.lock = threading.Lock()
        self.jobs = queue.Queue()
        self.edge_ok = True
        self._pyttsx = None
        threading.Thread(target=self._worker, daemon=True, name="rally-voice").start()

    def toggle_mute(self):
        self.muted = not self.muted
        self.gen += 1
        with self.lock:
            self.playlist.clear()
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        return self.muted

    def say(self, lines):
        self.gen += 1
        token = self.gen
        with self.lock:
            self.playlist.clear()
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
        if self.muted:
            return
        cleaned = [(a, (b or "").strip(), (c or b or "").strip()) for a, b, c in lines]
        cleaned = [row for row in cleaned if row[1] or row[2]]
        if cleaned:
            self.jobs.put((token, cleaned))

    def update(self):
        if self.muted:
            return
        try:
            if pygame.mixer.music.get_busy():
                return
        except pygame.error:
            return
        with self.lock:
            if not self.playlist:
                return
            path = self.playlist.pop(0)
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.95)
            pygame.mixer.music.play()
        except pygame.error:
            pass

    def _worker(self):
        while True:
            token, lines = self.jobs.get()
            for lang, text, roman in lines:
                if token != self.gen:
                    break
                path = self._synth(lang, text, roman)
                if not path or token != self.gen:
                    continue
                with self.lock:
                    if token == self.gen:
                        self.playlist.append(path)

    def _synth(self, lang, text, roman):
        voice = VOICE_EN if lang == "en" else VOICE_TE
        spoken = text if (lang == "en" or self.edge_ok) else roman
        key = hashlib.md5(f"{voice}|{spoken}".encode("utf-8")).hexdigest()
        path = os.path.join(VOICE_CACHE, f"{key}.mp3")
        wav_path = os.path.join(VOICE_CACHE, f"{key}.wav")
        if os.path.isfile(path) and os.path.getsize(path) > 512:
            return path
        if os.path.isfile(wav_path) and os.path.getsize(wav_path) > 512:
            return wav_path
        if self.edge_ok:
            try:
                asyncio.run(self._edge_save(spoken, voice, path))
                if os.path.isfile(path) and os.path.getsize(path) > 512:
                    return path
            except Exception:
                self.edge_ok = False
        return self._sapi_save(roman if lang == "te" else text, wav_path)

    async def _edge_save(self, text, voice, path):
        import edge_tts

        tmp = path + ".part"
        await edge_tts.Communicate(text, voice).save(tmp)
        os.replace(tmp, path)

    def _sapi_save(self, text, path):
        try:
            import pyttsx3
        except ImportError:
            return None
        if self._pyttsx is None:
            self._pyttsx = pyttsx3.init()
            self._pyttsx.setProperty("rate", 165)
        self._pyttsx.save_to_file(text, path)
        self._pyttsx.runAndWait()
        if os.path.isfile(path) and os.path.getsize(path) > 512:
            return path
        return None


PRAISE = [
    ("Super star!", "సూపర్ రా! చాలా బాగుంది!", "Super ra! Chala bagundi!"),
    ("You counted it!", "బాగా లెక్క పెట్టావ్ రా!", "Baga lekka pettav ra!"),
    ("Brain power!", "బుర్ర బాగా పని చేసింది రా!", "Burra baga pani chesindi ra!"),
    ("Yes! High five!", "అయ్యింది! హై ఫైవ్!", "Ayyindi! High five!"),
    ("Wow, so smart!", "వావ్, నువ్వు చాలా తెలివిగా ఉన్నావ్ రా!", "Wow, nuvvu chala teliviga unnav ra!"),
    ("Rainbow move!", "రెయిన్‌బో మూవ్ రా!", "Rainbow move ra!"),
    ("You got it!", "దొరికింది రా!", "Dorikindi ra!"),
]
COACH_TRY = [
    ("Almost! Let’s look together.", "దగ్గరొచ్చావ్ రా! కలిసి చూద్దాం.", "Daggarochchav ra! Kalisi chuddam."),
    ("Good try — peek at the sparkle.", "ట్రై బాగుంది. స్పార్కిల్ చూడు.", "Try bagundi. Sparkle chudu."),
    ("So close! Count one more time.", "ఇంకా కాస్తే వస్తుంది. మళ్లీ లెక్క పెట్టు.", "Inka kaasthe vastundi. Malli lekka pettu."),
    ("Nice thinking. Here’s the one.", "ఆలోచన బాగుంది. ఇదిగో సమాధానం.", "Aalochana bagundi. Idigo samadhanam."),
]


def _opts_around(correct, lo, hi, n_wrong=2):
    """Unique nearby wrong answers — never copies of the correct one."""
    pool = [x for x in range(lo, hi + 1) if x != correct]
    random.shuffle(pool)
    wrong = pool[:n_wrong]
    extra = correct + 1
    while len(wrong) < n_wrong:
        if extra != correct and extra not in wrong:
            wrong.append(extra)
        extra += 1
    options = [correct] + wrong
    random.shuffle(options)
    return options, options.index(correct)


def _pick_kind(level, last_kind=None, easy=False):
    if easy:
        pool = ["count", "count", "compare", "after"]
    elif level <= 0:
        pool = ["count", "count", "count", "compare", "numword"]
    elif level == 1:
        pool = ["count", "compare", "add", "missing", "after", "numword"]
    else:
        pool = ["count", "compare", "add", "sub", "missing", "after", "shapes", "color", "numword"]
    unique = [k for k in pool if k != last_kind]
    return random.choice(unique or pool)


def make_question(level, last_kind=None, easy=False):
    max_n = [5, 8, 10][level]
    if easy:
        max_n = min(max_n, 5)
    kind = _pick_kind(level, last_kind, easy)

    if kind == "count":
        n = random.randint(1, max_n)
        item = random.choice(["apple", "banana", "berry"])
        names = {"apple": "apples", "banana": "bananas", "berry": "berries"}
        te_name, roman_name = TE_ITEM[item]
        options, idx = _opts_around(n, 1, max_n + 1)
        return {
            "kind": "count",
            "prompt": f"How many {names[item]}?",
            "prompt_te": f"ఎన్ని {te_name} ఉన్నాయ్ రా?",
            "hint": "Touch each one as you count.",
            "hint_te": "ఒక్కొక్కటి టచ్ చేస్తూ లెక్క పెట్టు.",
            "speak_en": f"How many {names[item]}? Count them slowly.",
            "speak_te": f"ఎన్ని {te_name} ఉన్నాయ్ రా? లెక్క పెట్టు.",
            "speak_te_roman": f"Enni {roman_name} unnai ra? Lekka pettu.",
            "item": item,
            "count": n,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "compare":
        a, b = random.randint(1, max_n), random.randint(1, max_n)
        while a == b:
            b = random.randint(1, max_n)
        bigger = random.random() < 0.5
        correct = max(a, b) if bigger else min(a, b)
        options = [a, b]
        random.shuffle(options)
        if bigger:
            prompt, prompt_te = "Which number is BIGGER?", "ఏ నెంబర్ పెద్దది రా?"
            speak_en = f"Which number is bigger? {a}, or {b}?"
            speak_te = f"ఏ నెంబర్ పెద్దది రా? {a} లేదా {b}?"
            speak_roman = f"E number peddadi ra? {a} leda {b}?"
            hint, hint_te = "The bigger one comes later when we count.", "లెక్క పెడితే తర్వాత వచ్చేది పెద్దది."
        else:
            prompt, prompt_te = "Which number is SMALLER?", "ఏ నెంబర్ చిన్నది రా?"
            speak_en = f"Which number is smaller? {a}, or {b}?"
            speak_te = f"ఏ నెంబర్ చిన్నది రా? {a} లేదా {b}?"
            speak_roman = f"E number chinnadi ra? {a} leda {b}?"
            hint, hint_te = "The smaller one comes first when we count.", "లెక్క పెడితే ముందు వచ్చేది చిన్నది."
        return {
            "kind": "compare",
            "prompt": prompt,
            "prompt_te": prompt_te,
            "hint": hint,
            "hint_te": hint_te,
            "speak_en": speak_en,
            "speak_te": speak_te,
            "speak_te_roman": speak_roman,
            "a": a,
            "b": b,
            "options": [str(o) for o in options],
            "correct": options.index(correct),
        }

    if kind == "add":
        cap = 5 if easy else (6 if level == 1 else 9)
        a = random.randint(1, cap - 1)
        b = random.randint(1, cap - a)
        options, idx = _opts_around(a + b, 1, cap + 3)
        item = random.choice(["apple", "berry"])
        return {
            "kind": "add",
            "prompt": "How many altogether?",
            "prompt_te": "మొత్తం ఎన్ని అవుతాయ్ రా?",
            "hint": "Count the first group, then keep going.",
            "hint_te": "ముందు ఇవి, తర్వాత అవి. కలిపి లెక్క పెట్టు.",
            "speak_en": f"{a} plus {b}. How many altogether?",
            "speak_te": f"{a} ప్లస్ {b}. మొత్తం ఎన్ని అవుతాయ్ రా?",
            "speak_te_roman": f"{a} plus {b}. Mottam enni avuthayi ra?",
            "item": item,
            "a": a,
            "b": b,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "sub":
        a = random.randint(2, max_n)
        b = random.randint(1, a - 1)
        options, idx = _opts_around(a - b, 0, max_n)
        item = random.choice(["apple", "berry"])
        return {
            "kind": "sub",
            "prompt": "How many are left?",
            "prompt_te": "ఇంకా ఎన్ని మిగిలాయ్ రా?",
            "hint": "Start with the big group, then take some away.",
            "hint_te": "పెద్ద గ్రూప్ నుంచి తీసేయ్యి.",
            "speak_en": f"{a} take away {b}. How many are left?",
            "speak_te": f"{a} తీసేస్తే {b}. ఇంకా ఎన్ని మిగిలాయ్ రా?",
            "speak_te_roman": f"{a} teeseyyi {b}. Inka enni migilayi ra?",
            "item": item,
            "a": a,
            "b": b,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "missing":
        start = random.randint(1, 4)
        seq = [start, start + 1, start + 2, start + 3]
        hole = random.randint(1, 2)
        hidden = seq[hole]
        show = [str(n) if i != hole else "?" for i, n in enumerate(seq)]
        options, idx = _opts_around(hidden, 1, 12)
        spoken_seq = ", ".join("what" if t == "?" else t for t in show)
        return {
            "kind": "missing",
            "prompt": "What number is hiding?",
            "prompt_te": "ఏ నెంబర్ దాగింది రా?",
            "hint": "Count up: each step adds one.",
            "hint_te": "ఒకటి పెంచుకుంటూ లెక్క పెట్టు.",
            "speak_en": f"What number is hiding? {spoken_seq}.",
            "speak_te": f"ఏ నెంబర్ దాగింది రా? {spoken_seq}.",
            "speak_te_roman": f"E number daagindi ra? {spoken_seq}.",
            "show": show,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "after":
        n = random.randint(1, max(2, max_n - 1))
        options, idx = _opts_around(n + 1, 1, max_n + 1)
        te_n, roman_n = te_num(n)
        te_next, roman_next = te_num(n + 1)
        return {
            "kind": "after",
            "prompt": f"What comes AFTER {n}?",
            "prompt_te": f"{te_n} తర్వాత ఏమి వస్తుంది రా?",
            "hint": "Count one more.",
            "hint_te": "ఇంకో ఒకటి లెక్క పెట్టు.",
            "speak_en": f"What comes after {n}?",
            "speak_te": f"{te_n} తర్వాత ఏమి వస్తుంది రా?",
            "speak_te_roman": f"{roman_n} tarvatha emi vastundi ra? {roman_next}.",
            "n": n,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "numword":
        n = random.randint(1, min(max_n, 10))
        words = {1: "ONE", 2: "TWO", 3: "THREE", 4: "FOUR", 5: "FIVE", 6: "SIX", 7: "SEVEN", 8: "EIGHT", 9: "NINE", 10: "TEN"}
        te_n, roman_n = te_num(n)
        options, idx = _opts_around(n, 1, max_n + 1)
        return {
            "kind": "numword",
            "prompt": f"Which number is {words[n]}?",
            "prompt_te": f"{te_n} ఏ నెంబర్ రా?",
            "hint": "Say the word, then find the digit.",
            "hint_te": "పేరు చెప్పి, నెంబర్ కనుక్కో.",
            "speak_en": f"Which number is {words[n].lower()}?",
            "speak_te": f"{te_n} ఏ నెంబర్ రా?",
            "speak_te_roman": f"{roman_n} e number ra?",
            "n": n,
            "word": words[n],
            "options": [str(o) for o in options],
            "correct": idx,
        }

    if kind == "shapes":
        target = random.choice(["circle", "square", "star"])
        total = random.randint(5, 8)
        n_target = random.randint(1, 4)
        items = [target] * n_target
        others = [s for s in ("circle", "square", "triangle", "star") if s != target]
        while len(items) < total:
            items.append(random.choice(others))
        random.shuffle(items)
        options, idx = _opts_around(n_target, 0, 6)
        word = {"circle": "circles", "square": "squares", "star": "stars"}[target]
        te_word, roman_word = TE_SHAPE[target]
        return {
            "kind": "shapes",
            "prompt": f"How many {word}?",
            "prompt_te": f"ఎన్ని {te_word} ఉన్నాయ్ రా?",
            "hint": "Look only for that shape.",
            "hint_te": "ఆ షేప్ మాత్రమే చూడు.",
            "speak_en": f"How many {word} do you see?",
            "speak_te": f"ఎన్ని {te_word} ఉన్నాయ్ రా? ఆ షేప్ మాత్రమే చూడు.",
            "speak_te_roman": f"Enni {roman_word} unnai ra? Aa shape matrame chudu.",
            "items": items,
            "options": [str(o) for o in options],
            "correct": idx,
        }

    colors = [
        ("RED", (232, 72, 85)),
        ("BLUE", (70, 130, 250)),
        ("YELLOW", (250, 200, 40)),
        ("GREEN", (70, 180, 90)),
    ]
    chosen = random.sample(colors, 3)
    target_i = random.randint(0, 2)
    en_name = chosen[target_i][0]
    te_name, roman_name = TE_COLOR[en_name]
    return {
        "kind": "color",
        "prompt": f"Tap the {en_name} balloon!",
        "prompt_te": f"{te_name} బెలూన్ ని టచ్ చెయ్యి రా!",
        "hint": "Say the color out loud, then find it.",
        "hint_te": "కలర్ పేరు చెప్పి, దాన్ని కనుక్కో.",
        "speak_en": f"Tap the {en_name.lower()} balloon!",
        "speak_te": f"{te_name} బెలూన్ ని టచ్ చెయ్యి రా!",
        "speak_te_roman": f"{roman_name} balloon ni touch cheyyi ra!",
        "balloons": chosen,
        "options": [c[0].title() for c in chosen],
        "option_te": [TE_COLOR[c[0]][0] for c in chosen],
        "correct": target_i,
    }


class Particle:
    def __init__(self, x, y, color, burst=False):
        self.x, self.y = x, y
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(80, 280) if burst else random.uniform(40, 140)
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd - random.uniform(40, 120)
        self.life = random.uniform(0.5, 1.2)
        self.max = self.life
        self.color = color
        self.size = random.randint(4, 10)
        self.star = random.random() < 0.35

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 380 * dt

    def draw(self, surf):
        if self.life <= 0:
            return
        a = clamp(self.life / self.max, 0, 1)
        if self.star:
            pygame.draw.polygon(surf, self.color, star_points(self.x, self.y, self.size, self.size * 0.45))
        else:
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), max(1, int(self.size * a)))


class Button:
    def __init__(self, rect, text, color, callback, sub=None, radius=22):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.sub = sub
        self.color = color
        self.callback = callback
        self.radius = radius
        self.hover = False
        self.press = 0

    def handle(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            self.press = 8
            self.callback()
            return True
        return False

    def draw(self, surf, font, font_small=None):
        r = self.rect.copy()
        if self.hover:
            r.inflate_ip(8, 6)
        if self.press:
            r.y += 3
            self.press -= 1
        shadow_rect(surf, r, self.radius)
        round_rect(surf, self.color, r, self.radius)
        shine = pygame.Rect(r.x + 10, r.y + 6, r.w - 20, int(r.h * 0.38))
        s = pygame.Surface((max(1, shine.w), max(1, shine.h)), pygame.SRCALPHA)
        pygame.draw.rect(s, (255, 255, 255, 55), s.get_rect(), border_radius=self.radius)
        surf.blit(s, shine.topleft)
        draw_text(surf, font, self.text, WHITE, center=r.center if not self.sub else (r.centerx, r.centery - 12))
        if self.sub and font_small:
            draw_text(surf, font_small, self.sub, WHITE, center=(r.centerx, r.centery + 18))


class Game:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2, 1024)
        pygame.init()
        pygame.display.set_caption("Rainbow Rally  ★  English + తెలుగు")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.t = 0.0
        self.font_xl = pygame.font.SysFont("comicsansms", 58, bold=True)
        self.font_lg = pygame.font.SysFont("comicsansms", 34, bold=True)
        self.font = pygame.font.SysFont("segoeui", 30, bold=True)
        self.font_md = pygame.font.SysFont("segoeui", 22, bold=True)
        self.font_sm = pygame.font.SysFont("segoeui", 17)
        self.font_te, self.te_ok = load_te_font(24, bold=True)
        self.font_te_sm, _ = load_te_font(18)
        try:
            self.sfx = make_sounds()
        except pygame.error:
            self.sfx = {}
        self.progress = _load_progress()
        self.state = "home"
        self.level = 1
        self.practice = False
        self.paused = False
        self.player_id = "pip"
        self.bots = []
        self.track_len = 8
        self.positions = {}
        self.display_pos = {}
        self.stars = 0
        self.streak = 0
        self.best_streak = 0
        self.asked = 0
        self.correct_n = 0
        self.round_n = 1
        self.question = None
        self.feedback = None
        self.lock = False
        self.particles = []
        self.coach = "Answer to zoom down the rainbow track!"
        self.coach_te = "జవాబు చెప్పు రా — ట్రాక్ మీద ఊగుతాం!"
        self.coach_roman = "Javabu cheppu ra — track meeda oogutham!"
        self.winner = None
        self.shake = 0
        self.hint_timer = 0
        self.last_kind = None
        self.wrong_run = 0
        self.buttons = []
        self.answer_btns = []
        self.voice = Commentator()
        self.mute_rect = pygame.Rect(W - 70, 16, 50, 50)
        self.hint_rect = pygame.Rect(W - 130, 16, 50, 50)
        self.coach_rect = pygame.Rect(56, 12, 640, 78)
        self._sky_img = pygame.Surface((W, H))
        for y in range(H):
            t = y / H
            pygame.draw.line(
                self._sky_img,
                (
                    int(lerp(SKY_TOP[0], SKY_BOT[0], t)),
                    int(lerp(SKY_TOP[1], SKY_BOT[1], t)),
                    int(lerp(SKY_TOP[2], SKY_BOT[2], t)),
                ),
                (0, y),
                (W, y),
            )
        self._build_home()
        self.voice.say(
            [
                ("en", "Welcome to Rainbow Rally! Let's learn English and Telugu together.", "Welcome to Rainbow Rally!"),
                (
                    "te",
                    "రెయిన్‌బో రాలీకి స్వాగతం రా! ఇంగ్లీష్, తెలుగు రెండూ నేర్చుకుందాం.",
                    "Rainbow Rally ki swagatham ra! English, Telugu rendu nerchukundam.",
                ),
            ]
        )

    def play(self, name):
        snd = self.sfx.get(name)
        if snd:
            snd.play()

    def burst(self, x, y, n=18):
        for _ in range(n):
            self.particles.append(Particle(x, y, random.choice(PALETTE_BTNS), burst=True))

    def _te(self, telugu, roman):
        return telugu if self.te_ok else roman

    def _build_home(self):
        self.practice = False
        self.buttons = [
            Button((W // 2 - 390, 470, 360, 88), "Race!  రేస్", CORAL, self._go_chars, "Beat the friends"),
            Button((W // 2 + 30, 470, 360, 88), "Practice  ప్రాక్టీస్", MINT, self._go_practice, "No rush, just learn"),
        ]

    def _go_practice(self):
        self.practice = True
        self._go_chars()

    def _set_coach(self, en, te, roman=None):
        self.coach, self.coach_te = en, te
        self.coach_roman = roman or te
        self.voice.say([("en", en, en), ("te", te, roman or te)])

    def _speak_question(self):
        q = self.question
        if not q:
            return
        self.voice.say(
            [
                ("en", q["speak_en"], q["speak_en"]),
                ("te", q["speak_te"], q.get("speak_te_roman", q["speak_te"])),
            ]
        )

    def _go_chars(self):
        self.play("click")
        self.state = "chars"
        self.buttons = []
        self.voice.say(
            [
                ("en", "Who will you be? Tap a friend.", "Who will you be? Tap a friend."),
                ("te", "నువ్వు ఎవరవుతావ్ రా? ఒక ఫ్రెండ్ ని టచ్ చెయ్యి.", "Nuvvu evaravuthav ra? Oka friend ni touch cheyyi."),
            ]
        )

    def _pick_char(self, cid):
        self.play("click")
        self.player_id = cid
        others = [c["id"] for c in CHARACTERS if c["id"] != cid]
        random.shuffle(others)
        self.bots = others[:2]
        ch = next(c for c in CHARACTERS if c["id"] == cid)
        self.voice.say(
            [
                ("en", f"Yay! You picked {ch['name']}. Now pick a path.", f"Yay! You picked {ch['name']}."),
                (
                    "te",
                    f"సూపర్! {ch['name']} ని ఎంచుకున్నావ్ రా. ఇప్పుడు పాత్ ఎంచుకో.",
                    f"Super! {ch['name']} ni enchukunnav ra. Ippudu path enchuko.",
                ),
            ]
        )
        self.state = "level"
        self.buttons = [
            Button((180, 300, 280, 120), "Explorer", MINT, lambda: self._start(0), "చిన్న లెక్కలు", 28),
            Button((500, 300, 280, 120), "Adventurer", SKY_BTN, lambda: self._start(1), "లెక్క + యాడ్", 28),
            Button((820, 300, 280, 120), "Champion", LAVENDER, lambda: self._start(2), "షేప్స్ & కలర్స్", 28),
        ]

    def _start(self, level):
        self.play("whoosh")
        self.level = level
        self.track_len = [6, 8, 10][level]
        ids = [self.player_id] + self.bots
        self.positions = {i: 0 for i in ids}
        self.display_pos = {i: 0.0 for i in ids}
        self.stars = self.streak = self.best_streak = 0
        self.asked = self.correct_n = 0
        self.last_kind = None
        self.wrong_run = 0
        self.round_n = 1
        self.winner = None
        self.feedback = None
        self.lock = False
        self.paused = False
        self.hint_timer = 0
        self.coach = "You can do it! Count out loud."
        self.coach_te = "నువ్వు చేయగలవ్ రా! గట్టిగా లెక్క పెట్టు."
        self.coach_roman = "Nuvvu cheyagalav ra! Gattiga lekka pettu."
        self.state = "play"
        self.buttons = []
        self._next_question(speak=False)
        q = self.question
        mode = "Practice time! No rush." if self.practice else "Race time! First to the flag wins."
        mode_te = "ప్రాక్టీస్ టైమ్ రా! తొందర లేదు." if self.practice else "రేస్ టైమ్ రా! ఫ్లాగ్ దగ్గరకు వెళ్దాం."
        mode_ro = "Practice time ra!" if self.practice else "Race time ra! Flag daggara veldam."
        intros = [
            ("Explorer path! Little numbers. You can do it!", "ఎక్స్‌ప్లోరర్ పాత్ రా! చిన్న లెక్కలు. నువ్వు చేయగలవ్.", "Explorer path ra! Chinna lekkalu."),
            ("Adventurer path! Counting and adding. Let's go!", "అడ్వెంచరర్ పాత్! లెక్క పెట్టి కలుపుతాం. వెళ్దాం రా!", "Adventurer path! Lekka petti kalupudam."),
            ("Champion path! Shapes and colors. Super star time!", "ఛాంపియన్ పాత్! షేప్స్, కలర్స్. సూపర్ స్టార్ టైమ్ రా!", "Champion path! Super star time ra!"),
        ][level]
        self.voice.say(
            [
                ("en", mode + " " + intros[0], mode),
                ("te", mode_te + " " + intros[1], mode_ro),
                ("en", q["speak_en"], q["speak_en"]),
                ("te", q["speak_te"], q.get("speak_te_roman", q["speak_te"])),
            ]
        )

    def _bot_acc(self):
        return {0: (0.32, 0.22), 1: (0.48, 0.36), 2: (0.62, 0.48)}[self.level]

    def _next_question(self, speak=True):
        self.question = make_question(self.level, last_kind=self.last_kind, easy=self.wrong_run >= 2)
        self.last_kind = self.question["kind"]
        self.feedback = None
        self.lock = False
        self.hint_timer = 0
        self.answer_btns = []
        q = self.question
        n = len(q["options"])
        gap, bw = 24, 250
        x0 = (W - (n * bw + (n - 1) * gap)) // 2

        def make_cb(i):
            return lambda: self._answer(i)

        te_opts = q.get("option_te")
        for i, opt in enumerate(q["options"]):
            sub = te_opts[i] if te_opts else None
            self.answer_btns.append(
                Button((x0 + i * (bw + gap), 608, bw, 78), str(opt), PALETTE_BTNS[i % 5], make_cb(i), sub, 24)
            )
        if speak:
            self._speak_question()

    def _answer(self, idx):
        if self.lock or self.state != "play":
            return
        self.lock = True
        q = self.question
        ok = idx == q["correct"]
        self.feedback = {"ok": ok, "timer": 2.2, "picked": idx}
        self.asked += 1
        if ok:
            self.correct_n += 1
            self.wrong_run = 0
            self.play("yes")
            self.play("yes2")
            self.positions[self.player_id] += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self.stars += 1
            if self.streak % 3 == 0:
                self.positions[self.player_id] += 1
                self._set_coach("Streak bonus! Extra hop!", "స్ట్రీక్ బోనస్ రా! ఇంకో హాప్!", "Streak bonus ra! Inko hop!")
                self.play("star")
            else:
                self._set_coach(*random.choice(PRAISE))
            self.burst(W // 2, 420, 22)
        else:
            self.play("no")
            self.shake = 12
            self.streak = 0
            self.wrong_run += 1
            ans = q["options"][q["correct"]]
            te, roman = te_num(ans) if str(ans).isdigit() else (ans, ans)
            en, te_try, roman_try = random.choice(COACH_TRY)
            self._set_coach(f"{en} It’s {ans}.", f"{te_try} అది {te}.", f"{roman_try} Adi {roman}.")
        if not self.practice:
            acc = self._bot_acc()
            for i, bot in enumerate(self.bots):
                if random.random() < acc[i]:
                    self.positions[bot] += 1
        for rid, pos in self.positions.items():
            if pos >= self.track_len and self.winner is None:
                self.winner = self.player_id if self.positions[self.player_id] >= self.track_len else rid

    def _after_feedback(self):
        if self.winner:
            self.state = "end"
            self.play("win")
            self.burst(W // 2, H // 2, 60)
            self.progress["stars"] = self.progress.get("stars", 0) + self.stars
            self.progress["races"] = self.progress.get("races", 0) + 1
            _save_progress(self.progress)
            won = self.winner == self.player_id
            label = "Play again!  మళ్లీ ఆడుదాం"
            self.buttons = [
                Button((W // 2 - 200, 560, 400, 76), label, CORAL if won else SKY_BTN, self._go_chars),
            ]
            if won or self.practice:
                self.voice.say(
                    [
                        ("en", "You did it! What a super star!", "You did it! What a super star!"),
                        ("te", "చేసేసావ్ రా! సూపర్ స్టార్!", "Chesesav ra! Super star!"),
                    ]
                )
            else:
                self.voice.say(
                    [
                        ("en", "What a race! Champions keep trying.", "What a race! Champions keep trying."),
                        ("te", "ఏమి రేస్ రా! ఛాంపియన్స్ మళ్లీ ట్రై చేస్తారు.", "Emi race ra! Champions malli try chestharu."),
                    ]
                )
            return
        self.round_n += 1
        self._next_question()

    def _give_hint(self):
        if self.state != "play" or self.lock:
            return
        self.hint_timer = 99
        self.play("hint")
        q = self.question
        self.voice.say(
            [
                ("en", q["hint"], q["hint"]),
                ("te", q["hint_te"], q.get("speak_te_roman", q["hint_te"])),
            ]
        )

    def _sky(self):
        self.screen.blit(self._sky_img, (0, 0))
        cx, cy = 110, 90
        for i in range(10):
            ang = self.t * 0.25 + i * math.pi / 5
            pygame.draw.line(
                self.screen,
                (255, 236, 170),
                (cx, cy),
                (cx + math.cos(ang) * 78, cy + math.sin(ang) * 78),
                3,
            )
        pygame.draw.circle(self.screen, (255, 230, 140), (110, 90), 48)
        pygame.draw.circle(self.screen, SUN, (110, 90), 38)
        for i, (cx, cy, sc) in enumerate(((200, 70, 1), (520, 110, 0.8), (900, 60, 1.1), (1140, 120, 0.7))):
            self._cloud((cx + self.t * (18 + i * 6)) % (W + 220) - 80, cy, sc)
        pygame.draw.ellipse(self.screen, (154, 220, 140), (-80, 210, 520, 260))
        pygame.draw.ellipse(self.screen, (110, 200, 120), (340, 230, 620, 240))
        pygame.draw.ellipse(self.screen, (154, 220, 140), (860, 220, 560, 260))
        bx = (self.t * 40) % (W + 80) - 40
        by = 90 + math.sin(self.t * 2) * 8
        pygame.draw.ellipse(self.screen, (60, 60, 90), (bx, by, 22, 10))
        pygame.draw.polygon(self.screen, (80, 80, 120), [(bx + 8, by + 2), (bx - 6, by - 6), (bx + 4, by + 6)])
        pygame.draw.polygon(self.screen, (80, 80, 120), [(bx + 14, by + 2), (bx + 28, by - 6), (bx + 18, by + 6)])
        for i in range(8):
            fx = 80 + i * 150
            pygame.draw.circle(self.screen, (255, 120, 160), (fx, 248), 5)
            pygame.draw.circle(self.screen, (255, 200, 80), (fx + 40, 258), 4)

    def _cloud(self, x, y, s):
        pygame.draw.circle(self.screen, WHITE, (int(x), int(y)), int(22 * s))
        pygame.draw.circle(self.screen, WHITE, (int(x + 24 * s), int(y + 4 * s)), int(28 * s))
        pygame.draw.circle(self.screen, WHITE, (int(x + 50 * s), int(y)), int(20 * s))
        pygame.draw.ellipse(self.screen, WHITE, (x - 10 * s, y, 80 * s, 28 * s))

    def _track(self):
        area = pygame.Rect(40, 148, W - 80, 248)
        shadow_rect(self.screen, area, 28, 8, 35)
        round_rect(self.screen, TRACK, area, 28)
        frac = 0
        if self.player_id in self.display_pos and self.track_len:
            frac = clamp(self.display_pos[self.player_id] / self.track_len, 0, 1)
        rainbow = ((255, 107, 129), (255, 183, 77), GOLD, MINT, SKY_BTN, LAVENDER)
        bw = max(8, int((area.w - 40) * frac))
        for i, col in enumerate(rainbow):
            pygame.draw.rect(self.screen, col, (area.x + 20, area.y + 6 + i * 2, bw, 3), border_radius=2)
        pygame.draw.rect(self.screen, GRASS, (area.x, area.y, area.w, 18), border_top_left_radius=28, border_top_right_radius=28)
        pygame.draw.rect(self.screen, GRASS_DARK, (area.x, area.bottom - 16, area.w, 16), border_bottom_left_radius=28, border_bottom_right_radius=28)
        lanes = [self.player_id] + self.bots
        names = {c["id"]: c["name"] for c in CHARACTERS}
        pad_l, usable = 90, area.w - 170
        for i, rid in enumerate(lanes):
            ly = area.y + 55 + i * 62
            lane_col = [(255, 214, 160), (255, 226, 186), (255, 238, 210)][i]
            pygame.draw.rect(self.screen, lane_col, (area.x + 18, ly, area.w - 36, 36), border_radius=12)
            pygame.draw.line(self.screen, (255, 220, 140), (area.x + 20, ly + 18), (area.right - 20, ly + 18), 3)
            for k in range(self.track_len + 1):
                tx = area.x + pad_l + usable * (k / self.track_len)
                pygame.draw.circle(self.screen, (255, 250, 220), (int(tx), ly + 18), 6)
            fx = area.x + pad_l + usable
            pygame.draw.rect(self.screen, INK, (fx - 8, ly - 28, 16, 40))
            pygame.draw.polygon(self.screen, CORAL, [(fx + 8, ly - 28), (fx + 36, ly - 16), (fx + 8, ly - 4)])
            for row in range(4):
                for col in range(2):
                    if (row + col) % 2 == 0:
                        pygame.draw.rect(self.screen, WHITE, (fx - 6 + col * 6, ly - 26 + row * 8, 6, 8))
            draw_text(self.screen, self.font_sm, names[rid], INK_SOFT, midleft=(area.x + 16, ly - 8))
            self.display_pos[rid] = lerp(self.display_pos[rid], self.positions[rid], 0.12)
            px = area.x + pad_l + usable * (self.display_pos[rid] / self.track_len)
            if abs(self.display_pos[rid] - self.positions[rid]) > 0.05 and random.random() < 0.25:
                self.particles.append(Particle(px - 8, ly + 20, (210, 170, 110), burst=False))
            draw_character(
                self.screen,
                rid,
                px,
                ly + 18,
                0.95,
                self.t,
                celebrate=bool(self.feedback and self.feedback["ok"] and rid == self.player_id),
            )

    def _question_card(self):
        ox = int(math.sin(self.shake * 1.8) * 7) if self.shake else 0
        card = pygame.Rect(50 + ox, 400, W - 100, 276)
        shadow_rect(self.screen, card, 26)
        round_rect(self.screen, CARD, card, 26)
        q = self.question
        draw_text(self.screen, self.font_lg, q["prompt"], INK, center=(card.centerx, card.y + 26))
        draw_text(
            self.screen,
            self.font_te if self.te_ok else self.font_sm,
            self._te(q["prompt_te"], q.get("speak_te_roman", "")),
            INK_SOFT,
            center=(card.centerx, card.y + 56),
        )
        draw_text(self.screen, self.font_sm, q["hint"], INK_SOFT, center=(card.centerx, card.y + 80))
        vis = pygame.Rect(card.x + 30, card.y + 94, card.w - 60, 82)
        self._draw_visual(vis, q)
        show_hint = self.hint_timer > 8 and not self.lock
        for i, btn in enumerate(self.answer_btns):
            if show_hint and i == q["correct"]:
                round_rect(self.screen, GOLD, btn.rect.inflate(14, 12), 26)
            if self.feedback:
                if i == q["correct"]:
                    round_rect(self.screen, (80, 220, 140), btn.rect.inflate(10, 8), 26)
                elif i == self.feedback.get("picked") and not self.feedback["ok"]:
                    round_rect(self.screen, (255, 160, 170), btn.rect.inflate(8, 6), 26)
            btn.draw(self.screen, self.font, self.font_te_sm if (btn.sub and self.te_ok) else self.font_sm if btn.sub else None)
        round_rect(self.screen, BUBBLE, self.coach_rect, 20)
        draw_text(self.screen, self.font_md, self.coach, INK, midleft=(self.coach_rect.x + 16, self.coach_rect.y + 24))
        draw_text(
            self.screen,
            self.font_te_sm if self.te_ok else self.font_sm,
            self._te(self.coach_te, getattr(self, "coach_roman", "")),
            INK_SOFT,
            midleft=(self.coach_rect.x + 16, self.coach_rect.y + 52),
        )
        mode = "Practice" if self.practice else "Race"
        draw_text(self.screen, self.font_sm, "R hear again  •  H hint  •  P pause", INK_SOFT, topleft=(710, 16))
        draw_text(self.screen, self.font_md, f"★ {self.stars}   Streak {self.streak}", INK, topleft=(710, 38))
        draw_text(self.screen, self.font_sm, f"{mode}  •  Lap {self.round_n}", INK_SOFT, topleft=(710, 64))
        self._draw_mute()

    def _draw_mute(self):
        round_rect(self.screen, GOLD, self.hint_rect, 14)
        draw_text(self.screen, self.font_md, "H", INK, center=self.hint_rect.center)
        round_rect(self.screen, CORAL if self.voice.muted else MINT, self.mute_rect, 14)
        label = "X" if self.voice.muted else "♪"
        draw_text(self.screen, self.font, label, WHITE, center=self.mute_rect.center)

    def _draw_visual(self, rect, q):
        kind = q["kind"]
        if kind == "count":
            n, fn = q["count"], ITEM_DRAW[q["item"]]
            gap = 70
            x0 = rect.centerx - (min(n, 6) - 1) * gap / 2
            for i in range(n):
                x, y = int(x0 + (i % 6) * gap), rect.centery + (i // 6) * 44
                if int(self.t / 0.5) % max(n, 1) == i:
                    pygame.draw.circle(self.screen, GOLD, (x, y), 28, 3)
                fn(self.screen, x, y, 20)
        elif kind == "compare":
            for val, xx, col in ((q["a"], rect.centerx - 110, CORAL), (q["b"], rect.centerx + 110, SKY_BTN)):
                pygame.draw.circle(self.screen, col, (xx, rect.centery), 36)
                draw_text(self.screen, self.font_lg, str(val), WHITE, center=(xx, rect.centery))
                tn, rn = te_num(val)
                draw_text(
                    self.screen,
                    self.font_te_sm if self.te_ok else self.font_sm,
                    self._te(tn, rn),
                    INK_SOFT,
                    center=(xx, rect.centery + 40),
                )
            draw_text(self.screen, self.font_sm, "or", INK_SOFT, center=(rect.centerx, rect.centery - 8))
            draw_text(
                self.screen,
                self.font_te_sm if self.te_ok else self.font_sm,
                self._te("లేదా", "leda"),
                INK_SOFT,
                center=(rect.centerx, rect.centery + 14),
            )
        elif kind == "after":
            n = q["n"]
            for i, val in enumerate((n, "?")):
                xx = rect.centerx - 70 + i * 140
                round_rect(self.screen, PEACH if val != "?" else LAVENDER, pygame.Rect(xx - 36, rect.centery - 36, 72, 72), 16)
                draw_text(self.screen, self.font_lg, str(val), WHITE, center=(xx, rect.centery))
            draw_text(self.screen, self.font_sm, "then →", INK_SOFT, center=(rect.centerx, rect.centery))
        elif kind == "numword":
            round_rect(self.screen, LAVENDER, pygame.Rect(rect.centerx - 110, rect.centery - 34, 220, 68), 18)
            draw_text(self.screen, self.font_lg, q["word"], WHITE, center=(rect.centerx, rect.centery))
        elif kind == "add":
            fn = ITEM_DRAW[q["item"]]
            x = rect.x + 40
            for i in range(q["a"]):
                fn(self.screen, x + i * 44, rect.centery, 16)
            plus_x = x + q["a"] * 44 + 8
            draw_text(self.screen, self.font_lg, "+", INK, center=(plus_x, rect.centery))
            for i in range(q["b"]):
                fn(self.screen, plus_x + 36 + i * 44, rect.centery, 16)
        elif kind == "sub":
            fn = ITEM_DRAW[q["item"]]
            x = rect.x + 40
            for i in range(q["a"]):
                fn(self.screen, x + i * 40, rect.centery, 15)
            mx = x + q["a"] * 40 + 8
            draw_text(self.screen, self.font_lg, "−", INK, center=(mx, rect.centery))
            for i in range(q["b"]):
                xx = mx + 28 + i * 40
                fn(self.screen, xx, rect.centery, 15)
                pygame.draw.line(self.screen, CORAL, (xx - 12, rect.centery - 12), (xx + 12, rect.centery + 12), 3)
        elif kind == "missing":
            n, gap = len(q["show"]), 88
            x0 = rect.centerx - (n - 1) * gap / 2
            for i, token in enumerate(q["show"]):
                box = pygame.Rect(0, 0, 64, 64)
                box.center = (x0 + i * gap, rect.centery)
                round_rect(self.screen, LAVENDER if token == "?" else PEACH, box, 14)
                draw_text(self.screen, self.font_lg, token, WHITE, center=box.center)
        elif kind == "shapes":
            n, gap = len(q["items"]), 68
            x0 = rect.centerx - (n - 1) * gap / 2
            cols = {"circle": CORAL, "square": SKY_BTN, "triangle": MINT, "star": GOLD}
            for i, sh in enumerate(q["items"]):
                draw_shape(self.screen, sh, int(x0 + i * gap), rect.centery, 20, cols[sh])
        elif kind == "color":
            n, gap = len(q["balloons"]), 140
            x0 = rect.centerx - (n - 1) * gap / 2
            for i, (_name, col) in enumerate(q["balloons"]):
                draw_balloon(self.screen, int(x0 + i * gap), rect.centery - 6, 20, col)

    def _draw_home(self):
        self._sky()
        card = pygame.Rect(160, 110, W - 320, 250)
        shadow_rect(self.screen, card, 32)
        round_rect(self.screen, CARD, card, 32)
        draw_text(self.screen, self.font_xl, "Rainbow Rally", INK, center=(W // 2, 170))
        draw_text(
            self.screen,
            self.font_te if self.te_ok else self.font_md,
            self._te("ఇంగ్లీష్ + తెలంగాణ తెలుగు", "English + Telangana Telugu"),
            INK_SOFT,
            center=(W // 2, 230),
        )
        draw_text(self.screen, self.font, "Learn  •  Race  •  Shine", INK_SOFT, center=(W // 2, 275))
        total = self.progress.get("stars", 0)
        draw_text(self.screen, self.font_sm, f"Lifetime stars ★ {total}   •   Races {self.progress.get('races', 0)}", INK_SOFT, center=(W // 2, 318))
        for i, cid in enumerate(("pip", "buddy", "luna", "spark")):
            draw_character(self.screen, cid, 280 + i * 200, 430, 1.15, self.t)
        for b in self.buttons:
            b.draw(self.screen, self.font_lg, self.font_te_sm)
        draw_text(self.screen, self.font_sm, "Turn up the volume  ★  Click the speaker to mute", INK_SOFT, center=(W // 2, 680))
        self._draw_mute()

    def _draw_chars(self):
        self._sky()
        draw_text(self.screen, self.font_xl, "Who will you be?", INK, center=(W // 2, 70))
        draw_text(self.screen, self.font_te, "నువ్వు ఎవరవుతావ్ రా?", INK_SOFT, center=(W // 2, 120))
        mx, my = pygame.mouse.get_pos()
        self._char_rects = []
        for i, ch in enumerate(CHARACTERS):
            r = pygame.Rect(80 + i * 300, 180, 260, 380)
            self._char_rects.append((r, ch["id"]))
            rr = r.inflate(10, 10) if r.collidepoint(mx, my) else r
            shadow_rect(self.screen, rr, 28)
            round_rect(self.screen, WHITE, rr, 28)
            pygame.draw.rect(self.screen, ch["color"], (rr.x, rr.y, rr.w, 90), border_top_left_radius=28, border_top_right_radius=28)
            draw_character(self.screen, ch["id"], rr.centerx, rr.centery + 10, 1.55, self.t)
            draw_text(self.screen, self.font_lg, ch["name"], INK, center=(rr.centerx, rr.bottom - 78))
            draw_text(self.screen, self.font_sm, ch["title"], INK_SOFT, center=(rr.centerx, rr.bottom - 50))
            draw_text(self.screen, self.font_te_sm, ch["title_te"], INK_SOFT, center=(rr.centerx, rr.bottom - 28))
        self._draw_mute()

    def _draw_level(self):
        self._sky()
        draw_text(self.screen, self.font_xl, "Pick a path", INK, center=(W // 2, 100))
        draw_text(self.screen, self.font_te, "ఒక పాత్ ఎంచుకో రా", INK_SOFT, center=(W // 2, 155))
        draw_text(self.screen, self.font, "Start easy. Grow into a champion.", INK_SOFT, center=(W // 2, 210))
        for b in self.buttons:
            b.draw(self.screen, self.font_lg, self.font_te)
        draw_character(self.screen, self.player_id, W // 2, 530, 1.5, self.t)
        self._draw_mute()

    def _draw_end(self):
        self._sky()
        won = self.winner == self.player_id
        card = pygame.Rect(220, 70, W - 440, 460)
        shadow_rect(self.screen, card, 32)
        round_rect(self.screen, WHITE, card, 32)
        title = "You win the rally!" if won else "What a race!"
        title_te = "నువ్వు రాలీ గెలిచావ్ రా!" if won else "ఏమి రేస్ రా!"
        draw_text(self.screen, self.font_xl, title, INK, center=(W // 2, 130))
        draw_text(self.screen, self.font_te, title_te, INK_SOFT, center=(W // 2, 185))
        sub = "You practiced English and Telugu counting."
        sub_te = "ఇంగ్లీష్, తెలుగు లెక్కలు నేర్చుకున్నావ్ రా."
        if not won:
            sub = "You learned lots — champions keep racing!"
            sub_te = "చాలా నేర్చుకున్నావ్ — ఛాంపియన్స్ మళ్లీ ఆడతారు!"
        draw_text(self.screen, self.font_sm, sub, INK_SOFT, center=(W // 2, 230))
        draw_text(self.screen, self.font_te_sm, sub_te, INK_SOFT, center=(W // 2, 258))
        draw_text(self.screen, self.font_md, f"★ Stars  {self.stars}     Best streak  {self.best_streak}", INK, center=(W // 2, 292))
        badge = "Rainbow sticker!" if self.stars >= 8 else "Gold sticker!" if won else "Brave heart sticker!"
        draw_text(self.screen, self.font_sm, badge + f"   Lifetime ★ {self.progress.get('stars', 0)}", GOLD, center=(W // 2, 328))
        draw_character(self.screen, self.player_id, W // 2, 450, 1.55, self.t, celebrate=won)
        for b in self.buttons:
            b.draw(self.screen, self.font_lg, self.font_te_sm)
        self._draw_mute()

    def handle(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.mute_rect.collidepoint(event.pos):
            self.voice.toggle_mute()
            self.play("click")
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hint_rect.collidepoint(event.pos) and self.state == "play":
            self._give_hint()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_p and self.state == "play":
            self.paused = not self.paused
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_h and self.state == "play":
            self._give_hint()
            return
        if self.paused and self.state == "play":
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.paused = False
                self.state = "home"
                self._build_home()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.state == "play":
            if self.coach_rect.collidepoint(event.pos) and not self.lock:
                self._speak_question()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.state == "play":
                self.state = "home"
                self._build_home()
            else:
                pygame.quit()
                sys.exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and self.state == "play" and not self.lock:
            self._speak_question()
        if event.type == pygame.KEYDOWN and self.state == "play" and not self.lock:
            if event.key in (pygame.K_1, pygame.K_a):
                self._answer(0)
            elif event.key in (pygame.K_2, pygame.K_b) and len(self.answer_btns) > 1:
                self._answer(1)
            elif event.key in (pygame.K_3, pygame.K_c) and len(self.answer_btns) > 2:
                self._answer(2)
        if self.state == "chars" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for r, cid in getattr(self, "_char_rects", []):
                if r.collidepoint(event.pos):
                    self._pick_char(cid)
                    return
        for b in self.buttons:
            b.handle(event)
        if self.state == "play" and not self.lock:
            for b in self.answer_btns:
                b.handle(event)

    def update(self, dt):
        self.t += dt
        if self.paused:
            self.voice.update()
            return
        if self.shake:
            self.shake -= 1
        self.hint_timer += dt
        if self.feedback:
            self.feedback["timer"] -= dt
            if self.feedback["timer"] <= 0:
                self.feedback = None
                self._after_feedback()
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        if self.state == "end" and random.random() < 0.25:
            self.burst(random.randint(200, W - 200), random.randint(80, 280), 3)
        self.voice.update()

    def draw(self):
        if self.state == "home":
            self._draw_home()
        elif self.state == "chars":
            self._draw_chars()
        elif self.state == "level":
            self._draw_level()
        elif self.state == "play":
            self._sky()
            self._track()
            self._question_card()
            if self.paused:
                overlay = pygame.Surface((W, H), pygame.SRCALPHA)
                overlay.fill((40, 30, 60, 140))
                self.screen.blit(overlay, (0, 0))
                box = pygame.Rect(340, 160, 600, 320)
                shadow_rect(self.screen, box, 28)
                round_rect(self.screen, WHITE, box, 28)
                draw_text(self.screen, self.font_xl, "Paused", INK, center=(W // 2, 220))
                pct = int(100 * self.correct_n / self.asked) if self.asked else 0
                draw_text(self.screen, self.font_md, f"Stars {self.stars}   Correct {self.correct_n}/{self.asked}  ({pct}%)", INK, center=(W // 2, 290))
                draw_text(self.screen, self.font_sm, "Best streak " + str(self.best_streak), INK_SOFT, center=(W // 2, 330))
                draw_text(self.screen, self.font_sm, "Press P to resume   •   Esc for home", INK_SOFT, center=(W // 2, 390))
        elif self.state == "end":
            self._draw_end()
        for p in self.particles:
            p.draw(self.screen)

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                self.handle(event)
            pos = pygame.mouse.get_pos()
            if self.state in ("home", "level", "end"):
                for b in self.buttons:
                    b.hover = b.rect.collidepoint(pos)
            if self.state == "play":
                for b in self.answer_btns:
                    b.hover = b.rect.collidepoint(pos)
            self.update(dt)
            self.draw()
            pygame.display.flip()


def main():
    Game().run()


if __name__ == "__main__":
    main()
