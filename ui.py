import math
import random
import re
from functools import lru_cache
from pathlib import Path

import pygame

try:                                   # Pillow + Raqm = correct Malayalam letter shaping
    from PIL import Image, ImageDraw, ImageFont, features as _features
    _RAQM = bool(_features.check("raqm"))
except Exception:
    _RAQM = False

BASE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1280, 720              # logical game size (scaled to any window)

# ---- palette: red / green / blue first -------------------------------------
RED, GREEN, BLUE = (232, 57, 67), (40, 175, 90), (36, 118, 238)
DRED, DGREEN, DBLUE = (150, 28, 40), (20, 105, 55), (18, 62, 150)
WHITE = (255, 255, 255)
GOLD, GOLD_D = (255, 205, 40), (225, 150, 15)
RGB = [RED, GREEN, BLUE]


def shade(c, f):
    return tuple(int(x * f) for x in c)


def tint(c, f):
    return tuple(int(x + (255 - x) * f) for x in c)


def lerp(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def ease_out_back(t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def now():
    return pygame.time.get_ticks() / 1000


# ---- window <-> game coordinates ------------------------------------------
class _View:
    scale, ox, oy = 1.0, 0.0, 0.0


view = _View()


def to_canvas(p):
    return ((p[0] - view.ox) / view.scale, (p[1] - view.oy) / view.scale)


def mouse():
    x, y = to_canvas(pygame.mouse.get_pos())
    return int(x), int(y)


# ---- fonts & text ----------------------------------------------------------
_fonts, _pil_fonts, _pg_fonts = {}, {}, {}
_ml = {"ready": False, "path": None}
_NAMES = ("nirmalaui", "notosansmalayalam", "kartika", "malayalamsangammn",
          "malayalammn", "rachana", "meera")


def latin(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("comicsansms,arialrounded,arial,verdana,dejavusans",
                                           size, bold=True)
    return _fonts[size]


def _ml_path():
    if not _ml["ready"]:
        _ml["ready"] = True
        folder = BASE / "fonts"
        files = (sorted(folder.rglob("*.ttf"), key=lambda p: ("Bold" not in p.name, p.name))
                 if folder.exists() else [])
        path = str(files[0]) if files else None
        if path is None:
            for n in _NAMES:
                path = pygame.font.match_font(n, bold=True) or pygame.font.match_font(n)
                if path:
                    break
        _ml["path"] = path
        print("Malayalam font   :", path or "NOT FOUND - put a .ttf file in the fonts folder")
        print("Malayalam shaping:", "Pillow + Raqm (best)" if (_RAQM and path) else "pygame-ce built-in")
    return _ml["path"]


def _malayalam(seg, size, color):
    global _RAQM
    path = _ml_path()
    if _RAQM and path:
        try:
            key = (path, size)
            if key not in _pil_fonts:
                _pil_fonts[key] = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
            f = _pil_fonts[key]
            asc, desc = f.getmetrics()
            w = int(f.getlength(seg, language="ml")) + 10
            img = Image.new("RGBA", (w, asc + desc + 8), (0, 0, 0, 0))
            ImageDraw.Draw(img).text((5, 3), seg, font=f, fill=tuple(color) + (255,), language="ml")
            return pygame.image.frombuffer(img.tobytes(), img.size, "RGBA").convert_alpha()
        except Exception as exc:
            print("Pillow rendering failed, using pygame:", exc)
            _RAQM = False
    key = (path, size)
    if key not in _pg_fonts:
        f = pygame.font.Font(path, size) if path else pygame.font.Font(None, size)
        if hasattr(f, "set_script"):
            try:
                f.set_script("Mlym")
            except Exception:
                pass
        _pg_fonts[key] = f
    return _pg_fonts[key].render(seg, True, color)


_SPLIT = re.compile(r"([\x00-\x7f]+)")


@lru_cache(maxsize=1024)
def text_surface(text, size, color):
    """Digits/English use the round font, Malayalam uses the shaped Malayalam renderer."""
    parts = []
    for seg in _SPLIT.split(text):
        if not seg:
            continue
        parts.append(latin(size).render(seg, True, color) if seg.isascii()
                     else _malayalam(seg, size, color))
    if not parts:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    w = sum(p.get_width() for p in parts)
    h = max(p.get_height() for p in parts)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    x = 0
    for p in parts:
        surf.blit(p, (x, (h - p.get_height()) // 2))
        x += p.get_width()
    return surf


def draw_text(surf, text, size, color=DBLUE, center=None, topleft=None, shadow=True, max_w=None):
    while max_w and size > 16 and text_surface(text, size, color).get_width() > max_w:
        size -= 2
    img = text_surface(text, size, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    if shadow:
        sh = text_surface(text, size, (0, 0, 0) if sum(color) > 600 else (255, 255, 255))
        surf.blit(sh, rect.move(2, 2))
    surf.blit(img, rect)
    return rect


# ---- shapes -----------------------------------------------------------------
def draw_card(surf, rect, color=WHITE, radius=28, border=None, shadow=True):
    rect = pygame.Rect(rect)
    if shadow:
        pygame.draw.rect(surf, (130, 155, 195), rect.move(0, 8), border_radius=radius)
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surf, border, rect, 6, border_radius=radius)


def draw_star(surf, c, r, color=GOLD, outline=GOLD_D, width=3, rot=0.0):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + rot + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((c[0] + rad * math.cos(ang), c[1] + rad * math.sin(ang)))
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, outline, pts, width)


def draw_check(surf, center, size=34, color=GREEN, width=12):
    cx, cy = center
    pygame.draw.lines(surf, color, False,
                      [(cx - size, cy), (cx - size * 0.25, cy + size * 0.75), (cx + size, cy - size * 0.8)],
                      width)


def draw_mascot(surf, center, size, t, cheer=False):
    """Friendly star that blinks, waves and slowly changes red -> green -> blue."""
    cx, cy = center
    cy += math.sin(t * 3) * 8
    col = RGB[int(t / 2.5) % 3]
    dark = shade(col, 0.6)
    draw_star(surf, (cx, cy), size, col, dark, 5, rot=math.sin(t * 2) * 0.1)
    wave = math.sin(t * 7) * size * 0.16 if cheer else math.sin(t * 3) * size * 0.06
    for sx in (-1, 1):
        h = (int(cx + sx * size * 1.05), int(cy + size * 0.02 + wave * sx))
        pygame.draw.circle(surf, WHITE, h, int(size * 0.17))
        pygame.draw.circle(surf, dark, h, int(size * 0.17), 3)
    blink = (t % 3.4) < 0.12
    for dx in (-0.26, 0.26):
        ex, ey = int(cx + dx * size), int(cy - 0.08 * size)
        if blink:
            pygame.draw.line(surf, (30, 30, 60), (ex - 9, ey), (ex + 9, ey), 4)
        else:
            pygame.draw.circle(surf, WHITE, (ex, ey), int(size * 0.14))
            pygame.draw.circle(surf, (30, 30, 60), (ex, ey), int(size * 0.07))
        pygame.draw.circle(surf, (255, 170, 190), (int(cx + dx * 1.5 * size), int(cy + 0.14 * size)),
                           int(size * 0.1))
    if cheer:
        pygame.draw.ellipse(surf, (120, 30, 50), (cx - 0.16 * size, cy + 0.1 * size, 0.32 * size, 0.22 * size))
        pygame.draw.ellipse(surf, (255, 130, 150), (cx - 0.09 * size, cy + 0.2 * size, 0.18 * size, 0.1 * size))
    else:
        rect = pygame.Rect(0, 0, size * 0.7, size * 0.5)
        rect.center = (cx, cy + size * 0.12)
        pygame.draw.arc(surf, (120, 30, 50), rect, math.pi * 1.1, math.pi * 1.9, 5)


def icon_home(surf, r):
    cx, cy = r.center
    pygame.draw.polygon(surf, WHITE, [(cx - 32, cy), (cx, cy - 30), (cx + 32, cy)])
    pygame.draw.rect(surf, WHITE, (cx - 22, cy, 44, 28))
    pygame.draw.rect(surf, BLUE, (cx - 7, cy + 10, 14, 18))


def icon_speaker(surf, r):
    cx, cy = r.center
    pygame.draw.rect(surf, WHITE, (cx - 26, cy - 10, 14, 20))
    pygame.draw.polygon(surf, WHITE, [(cx - 12, cy - 10), (cx + 6, cy - 26), (cx + 6, cy + 26), (cx - 12, cy + 10)])
    pygame.draw.arc(surf, WHITE, (cx - 2, cy - 16, 32, 32), -0.9, 0.9, 4)
    pygame.draw.arc(surf, WHITE, (cx - 8, cy - 26, 52, 52), -0.9, 0.9, 4)


# ---- button -----------------------------------------------------------------
class Button:
    def __init__(self, rect, on_click, text="", color=RED, icon=None, size=48, delay=0.0, bob=0.0):
        self.rect = pygame.Rect(rect)
        self.on_click, self.text, self.color, self.icon, self.size = on_click, text, color, icon, size
        self.delay, self.bob = delay, bob
        self.phase = 0.0
        self.enabled = True
        self.pulse = False
        self.shake = 0.0
        self.t0 = now()

    def reset(self):
        self.t0 = now()

    def update(self, dt):
        self.shake = max(0.0, self.shake - dt)

    def handle(self, e):
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.enabled
                and self.rect.collidepoint(e.pos)):
            self.on_click()
            return True
        return False

    def _render(self, surf, r):
        color = self.color if self.enabled else (190, 196, 208)
        pygame.draw.rect(surf, shade(color, 0.6), r.move(0, 8), border_radius=26)
        pygame.draw.rect(surf, color, r, border_radius=26)
        pygame.draw.rect(surf, tint(color, 0.3), (r.x + 12, r.y + 8, r.w - 24, max(10, int(r.h * 0.28))),
                         border_radius=18)
        pygame.draw.rect(surf, WHITE, r, 4, border_radius=26)
        if self.icon:
            self.icon(surf, r)
        if self.text:
            cy = r.centery if not self.icon else r.bottom - 52
            draw_text(surf, self.text, self.size, WHITE, center=(r.centerx, cy), max_w=r.w - 24)

    def draw(self, surf):
        t = now()
        k = ease_out_back((t - self.t0 - self.delay) / 0.45)
        if k <= 0.02:
            return
        if self.enabled and self.rect.collidepoint(mouse()):
            k *= 1.06
        if self.pulse:
            k *= 1 + 0.08 * math.sin(t * 8)
        pad = 20
        tmp = pygame.Surface((self.rect.w + 2 * pad, self.rect.h + 2 * pad), pygame.SRCALPHA)
        self._render(tmp, pygame.Rect(pad, pad, self.rect.w, self.rect.h))
        if abs(k - 1) > 0.005:
            tmp = pygame.transform.smoothscale(
                tmp, (max(1, int(tmp.get_width() * k)), max(1, int(tmp.get_height() * k))))
        cx, cy = self.rect.center
        if self.bob:
            cy += math.sin(t * 2 + self.phase) * self.bob
        if self.shake > 0:
            cx += math.sin(self.shake * 50) * 12
        surf.blit(tmp, tmp.get_rect(center=(int(cx), int(cy))))


# ---- effects: confetti, rings, praise words ---------------------------------
class Effects:
    PALETTE = [RED, GREEN, BLUE, GOLD, WHITE]

    def __init__(self):
        self.parts, self.rings, self.pops = [], [], []

    def clear(self):
        self.parts, self.rings, self.pops = [], [], []

    def burst(self, x, y, n=90):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(150, 650)
            self.parts.append([x, y, math.cos(a) * s, math.sin(a) * s - 260, random.choice(self.PALETTE),
                               random.randint(8, 16), random.uniform(1.2, 2.2), random.randint(0, 2),
                               random.uniform(0, 6.28), random.uniform(-8, 8)])

    def ring(self, x, y, color=BLUE, maxr=150):
        self.rings.append([x, y, color, maxr, 0.0])

    def popup(self, text, x, y, color=RED):
        self.pops.append([text, x, y, color, 0.0])

    def update(self, dt):
        for q in self.parts:
            q[2] *= 0.99
            q[3] += 720 * dt
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[6] -= dt
            q[8] += q[9] * dt
        self.parts = [q for q in self.parts if q[6] > 0]
        for r in self.rings:
            r[4] += dt
        self.rings = [r for r in self.rings if r[4] < 0.7]
        for p in self.pops:
            p[4] += dt
        self.pops = [p for p in self.pops if p[4] < 1.9]

    def draw(self, surf):
        for x, y, color, maxr, age in self.rings:
            t = min(1.0, age / 0.6)
            rad = int(maxr * (1 - (1 - t) ** 3))
            if rad > 2:
                pygame.draw.circle(surf, color, (int(x), int(y)), rad, max(1, min(rad, int(12 * (1 - t)))))
        for x, y, _, _, c, s, _, kind, ang, _ in self.parts:
            if kind == 0:
                h = s * 0.6
                pts = [(x + math.cos(ang + da) * d, y + math.sin(ang + da) * d)
                       for da, d in ((0.5, s), (math.pi - 0.5, s), (math.pi + 0.5, s), (-0.5, s))]
                pygame.draw.polygon(surf, c, pts)
            elif kind == 1:
                pygame.draw.circle(surf, c, (int(x), int(y)), s // 2)
            else:
                draw_star(surf, (x, y), s * 0.8, c, shade(c, 0.7), 2, rot=ang)
        for text, x, y, col, age in self.pops:
            k = ease_out_back(age / 0.45)
            fade = 1.0 if age < 1.4 else max(0.0, 1 - (age - 1.4) / 0.5)
            body, out = text_surface(text, 104, col), text_surface(text, 104, WHITE)
            comp = pygame.Surface((body.get_width() + 16, body.get_height() + 16), pygame.SRCALPHA)
            for dx, dy in ((0, 0), (16, 0), (0, 16), (16, 16), (8, 0), (8, 16), (0, 8), (16, 8)):
                comp.blit(out, (dx, dy))
            comp.blit(body, (8, 8))
            if abs(k - 1) > 0.01:
                comp = pygame.transform.smoothscale(
                    comp, (max(1, int(comp.get_width() * k)), max(1, int(comp.get_height() * k))))
            comp.set_alpha(int(255 * fade))
            surf.blit(comp, comp.get_rect(center=(int(x), int(y - age * 30))))


# ---- animated background (drawn at full window size) ------------------------
class Background:
    def __init__(self):
        self.size, self.static = None, None
        self.clouds = [(random.random(), random.uniform(0.06, 0.36), random.uniform(0.7, 1.5),
                        random.uniform(10, 26)) for _ in range(6)]
        self.balloons = [(random.random(), random.random(), RGB[i % 3], random.uniform(0.035, 0.06),
                          random.uniform(0, 6.28)) for i in range(9)]

    def update(self, dt):
        pass

    def _build(self, w, h):
        s = pygame.Surface((w, h))
        top, bot = (110, 185, 255), (218, 242, 255)
        for y in range(h):
            pygame.draw.line(s, lerp(top, bot, y / h), (0, y), (w, y))
        sx, sy = int(w * 0.9), int(h * 0.14)
        for r, c in ((92, (232, 244, 255)), (66, (255, 244, 170)), (46, (255, 218, 70))):
            pygame.draw.circle(s, c, (sx, sy), r)
        pygame.draw.ellipse(s, (110, 200, 140), (int(-w * 0.15), int(h * 0.74), int(w * 0.75), int(h * 0.6)))
        pygame.draw.ellipse(s, (88, 190, 125), (int(w * 0.35), int(h * 0.78), int(w * 0.9), int(h * 0.6)))
        pygame.draw.ellipse(s, (60, 170, 100), (int(-w * 0.3), int(h * 0.90), int(w * 1.6), int(h * 0.5)))
        self.static, self.size = s, (w, h)

    @staticmethod
    def _cloud(surf, x, y, s):
        for dx, dy, r in ((0, 0, 34), (38, -14, 42), (80, 0, 34), (40, 10, 36)):
            pygame.draw.circle(surf, WHITE, (int(x + dx * s), int(y + dy * s)), int(r * s))
        pygame.draw.rect(surf, WHITE, (int(x - 6 * s), int(y + 4 * s), int(112 * s), int(30 * s)),
                         border_radius=int(15 * s))

    @staticmethod
    def _balloon(surf, x, y, col, s):
        rx, ry = int(26 * s), int(33 * s)
        pygame.draw.line(surf, (120, 130, 150), (int(x), int(y + ry)), (int(x + 6 * s), int(y + ry + 60 * s)), 2)
        pygame.draw.ellipse(surf, col, (int(x - rx), int(y - ry), rx * 2, ry * 2))
        pygame.draw.polygon(surf, shade(col, 0.7), [(x, y + ry - 2), (x - 6 * s, y + ry + 8 * s),
                                                    (x + 6 * s, y + ry + 8 * s)])
        pygame.draw.ellipse(surf, tint(col, 0.6),
                            (int(x - rx * 0.55), int(y - ry * 0.65), int(rx * 0.4), int(ry * 0.55)))

    def draw(self, surf):
        w, h = surf.get_size()
        if self.size != (w, h):
            self._build(w, h)
        surf.blit(self.static, (0, 0))
        t = now()
        sc = min(w / 1280, h / 720)
        for fx, fy, k, sp in self.clouds:
            self._cloud(surf, (fx * w + t * sp) % (w + 360) - 180, fy * h, k * sc)
        for fx, off, col, sp, ph in self.balloons:
            self._balloon(surf, fx * w + math.sin(t * 0.9 + ph) * 22,
                          h * (1.12 - ((t * sp + off) % 1.3)), col, sc)