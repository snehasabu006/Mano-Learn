import math

import pygame

import ui

FRUITS = ["apple", "orange", "coconut", "mango"]

_orig, _scaled, _cache = {}, {}, {}


def _photo(folder, name, size):
    """Real pictures: put images/<folder>/<name>.png (or .jpg) and it replaces the drawing."""
    ok = (folder, str(name))
    if ok not in _orig:
        img = None
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = ui.BASE / "images" / folder / f"{name}{ext}"
            if p.exists():
                try:
                    img = pygame.image.load(str(p)).convert_alpha()
                except pygame.error:
                    img = None
                break
        _orig[ok] = img
    if _orig[ok] is None:
        return None
    size = (max(1, int(size[0])), max(1, int(size[1])))
    key = (ok, size)
    if key not in _scaled:
        _scaled[key] = pygame.transform.smoothscale(_orig[ok], size)
    return _scaled[key]


# ---------------------------------------------------------------- fruits
def draw_fruit(surf, kind, c, r):
    r = int(r)
    if r < 3:
        return
    img = _photo("fruits", kind, (r * 2, r * 2))
    if img:
        surf.blit(img, img.get_rect(center=(int(c[0]), int(c[1]))))
        return
    x, y = int(c[0]), int(c[1])
    leaf = (50, 170, 70)
    pygame.draw.ellipse(surf, (222, 228, 240), (int(x - 0.8 * r), int(y + 0.82 * r), int(1.6 * r), int(0.3 * r)))
    if kind == "apple":
        for dx in (-0.3, 0.3):
            pygame.draw.circle(surf, (225, 45, 55), (int(x + dx * r), int(y + 0.08 * r)), int(r * 0.74))
        pygame.draw.line(surf, (110, 70, 30), (x, int(y - 0.55 * r)), (int(x + 0.12 * r), int(y - r)), 4)
        pygame.draw.ellipse(surf, leaf, (int(x + 0.1 * r), int(y - 1.0 * r), int(r * 0.55), int(r * 0.28)))
        pygame.draw.circle(surf, (255, 170, 170), (int(x - 0.45 * r), int(y - 0.15 * r)), int(r * 0.16))
    elif kind == "orange":
        pygame.draw.circle(surf, (255, 150, 30), (x, y), r)
        pygame.draw.circle(surf, (230, 115, 10), (x, y), r, 3)
        pygame.draw.ellipse(surf, leaf, (x, int(y - r * 1.05), int(r * 0.6), int(r * 0.3)))
        pygame.draw.circle(surf, (255, 205, 120), (int(x - 0.4 * r), int(y - 0.35 * r)), int(r * 0.17))
    elif kind == "coconut":
        pygame.draw.circle(surf, (115, 180, 65), (x, y), int(r * 0.95))
        pygame.draw.ellipse(surf, (90, 150, 50), (int(x - 0.8 * r), int(y + 0.1 * r), int(1.6 * r), int(0.8 * r)))
        pygame.draw.ellipse(surf, (215, 230, 140), (int(x - 0.6 * r), int(y - 0.9 * r), int(1.2 * r), int(0.7 * r)))
        pygame.draw.circle(surf, (140, 100, 50), (x, int(y - 0.6 * r)), int(r * 0.14))
        pygame.draw.circle(surf, (60, 110, 40), (x, y), int(r * 0.95), 3)
    else:
        pygame.draw.ellipse(surf, (255, 195, 50), (int(x - r), int(y - 0.7 * r), int(2 * r), int(1.5 * r)))
        pygame.draw.ellipse(surf, (255, 120, 60), (int(x + 0.1 * r), int(y - 0.2 * r), int(0.8 * r), int(0.9 * r)))
        pygame.draw.ellipse(surf, (230, 150, 20), (int(x - r), int(y - 0.7 * r), int(2 * r), int(1.5 * r)), 3)
        pygame.draw.ellipse(surf, leaf, (int(x - 0.2 * r), int(y - r), int(0.7 * r), int(0.3 * r)))


# ---------------------------------------------------------------- notes
# Colours follow the Mahatma Gandhi New Series notes that are in use today.
NOTE_COLORS = {10: (172, 114, 72), 20: (196, 208, 84), 50: (78, 196, 222), 100: (178, 150, 208),
               200: (248, 184, 52), 500: (156, 156, 146), 2000: (204, 84, 152)}
NOTE_WORDS = {10: "TEN", 20: "TWENTY", 50: "FIFTY", 100: "ONE HUNDRED", 200: "TWO HUNDRED",
              500: "FIVE HUNDRED", 2000: "TWO THOUSAND"}


def _portrait(s, cx, cy, H, dark, skin):
    pygame.draw.ellipse(s, dark, (int(cx - 0.46 * H), int(cy + 0.22 * H), int(0.92 * H), int(0.7 * H)))
    pygame.draw.rect(s, skin, (int(cx - 0.07 * H), int(cy + 0.1 * H), int(0.14 * H), int(0.22 * H)))
    hc, hr = (int(cx), int(cy - 0.12 * H)), int(0.25 * H)
    for sx in (-1, 1):
        e = (hc[0] + sx * hr, hc[1])
        pygame.draw.circle(s, skin, e, int(0.06 * H))
        pygame.draw.circle(s, dark, e, int(0.06 * H), 2)
    pygame.draw.circle(s, skin, hc, hr)
    pygame.draw.circle(s, dark, hc, hr, 3)
    for sx in (-1, 1):
        pygame.draw.circle(s, dark, (hc[0] + int(sx * 0.1 * H), hc[1] - int(0.02 * H)), int(0.07 * H), 2)
    pygame.draw.line(s, dark, (hc[0] - int(0.03 * H), hc[1] - int(0.02 * H)),
                     (hc[0] + int(0.03 * H), hc[1] - int(0.02 * H)), 2)
    pygame.draw.arc(s, dark, (hc[0] - int(0.09 * H), hc[1] + int(0.04 * H), int(0.18 * H), int(0.11 * H)),
                    math.pi * 1.1, math.pi * 1.9, 2)


def _emblem(s, cx, cy, sz, col):
    for dx in (-0.28, 0, 0.28):
        pygame.draw.ellipse(s, col, (int(cx + dx * sz - 0.16 * sz), int(cy - 0.32 * sz), int(0.32 * sz), int(0.42 * sz)))
    pygame.draw.rect(s, col, (int(cx - 0.5 * sz), int(cy + 0.1 * sz), int(sz), int(0.22 * sz)), border_radius=3)
    pygame.draw.circle(s, (255, 255, 255), (int(cx), int(cy + 0.21 * sz)), max(2, int(0.07 * sz)), 2)
    pygame.draw.rect(s, col, (int(cx - 0.4 * sz), int(cy + 0.32 * sz), int(0.8 * sz), int(0.12 * sz)))


def _note_surface(denom, w, h):
    base = NOTE_COLORS[denom]
    dark, mid = ui.shade(base, 0.42), ui.shade(base, 0.78)
    light, pale = ui.tint(base, 0.55), ui.tint(base, 0.8)
    body = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        pygame.draw.line(body, ui.lerp(light, ui.shade(base, 0.92), min(1, x / w * 1.15)), (x, 0), (x, h))
    for j in range(7):                                    # fine-print wave pattern
        pts = [(x, h * (0.12 + 0.13 * j) + math.sin(x * 0.045 + j * 0.9) * h * 0.035) for x in range(0, w + 4, 4)]
        pygame.draw.lines(body, mid, False, pts, 1)
    pygame.draw.ellipse(body, pale, (int(w * 0.84), int(h * 0.18), int(w * 0.13), int(h * 0.62)))   # watermark
    pygame.draw.ellipse(body, mid, (int(w * 0.84), int(h * 0.18), int(w * 0.13), int(h * 0.62)), 2)
    for y in range(0, h, 12):                                                                       # thread
        pygame.draw.line(body, dark, (int(w * 0.6), y), (int(w * 0.6), y + 7), 4)
    _portrait(body, w * 0.74, h * 0.5, h * 0.8, dark, pale)
    _emblem(body, w * 0.13, h * 0.66, h * 0.3, dark)
    for txt, size, cx, cy in (("RESERVE BANK OF INDIA", max(8, int(h * 0.075)), w * 0.4, h * 0.12),
                              (NOTE_WORDS[denom] + " RUPEES", max(8, int(h * 0.075)), w * 0.4, h * 0.9)):
        img = ui.text_surface(txt, size, dark)
        body.blit(img, img.get_rect(center=(int(cx), int(cy))))
    big = ui.text_surface(str(denom), int(h * 0.56), dark)
    body.blit(ui.text_surface(str(denom), int(h * 0.56), (255, 255, 255)),
              big.get_rect(center=(int(w * 0.35) - 2, int(h * 0.5) - 2)))
    body.blit(big, big.get_rect(center=(int(w * 0.35), int(h * 0.5))))
    for txt, cx, cy in ((str(denom), w * 0.08, h * 0.2), (str(denom), w * 0.93, h * 0.84)):
        img = ui.text_surface(txt, max(9, int(h * 0.14)), dark)
        body.blit(img, img.get_rect(center=(int(cx), int(cy))))
    pygame.draw.rect(body, mid, (7, 7, w - 14, h - 14), 2, border_radius=8)
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=12)
    body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.rect(body, dark, (0, 0, w, h), 3, border_radius=12)
    return body


def draw_note(surf, rect, denom):
    rect = pygame.Rect(rect)
    img = _photo("notes", denom, rect.size)
    if img:
        surf.blit(img, rect)
        pygame.draw.rect(surf, (90, 90, 90), rect, 2, border_radius=8)
        return
    key = ("note", denom, rect.w, rect.h)
    if key not in _cache:
        _cache[key] = _note_surface(denom, rect.w, rect.h)
    surf.blit(_cache[key], rect)


# ---------------------------------------------------------------- coins
SILVER = ((238, 240, 246), (138, 146, 164))
BRASS = ((252, 230, 150), (178, 134, 40))
COIN_SPECS = {
    "50p": dict(value="50", unit="PAISE", sides=0, bi=False, scale=0.70, metal=SILVER),
    "1": dict(value="1", unit="RUPEE", sides=0, bi=False, scale=0.76, metal=SILVER),
    "2": dict(value="2", unit="RUPEES", sides=11, bi=False, scale=0.86, metal=SILVER),
    "5": dict(value="5", unit="RUPEES", sides=0, bi=False, scale=0.84, metal=BRASS),
    "10": dict(value="10", unit="RUPEES", sides=0, bi=True, scale=1.0, metal=BRASS),
    "20": dict(value="20", unit="RUPEES", sides=12, bi=True, scale=1.0, metal=BRASS),
}


def _poly(cx, cy, r, n):
    return [(cx + r * math.cos(math.tau * k / n - math.pi / 2),
             cy + r * math.sin(math.tau * k / n - math.pi / 2)) for k in range(n)]


def _radial(s, c, r, light, dark, steps=16):
    for i in range(steps):
        k = i / (steps - 1)
        pygame.draw.circle(s, ui.lerp(dark, light, k), (int(c[0] - k * r * 0.18), int(c[1] - k * r * 0.18)),
                           max(1, int(r * (1 - 0.9 * k))))


def _arc_text(s, text, cx, cy, radius, size, color, top=True):
    n = len(text)
    step = math.degrees(size * 0.8 / radius)
    for i, ch in enumerate(text):
        th = (i - (n - 1) / 2) * step
        img = ui.text_surface(ch, size, color)
        a = math.radians(th)
        if top:
            x, y, img = cx + radius * math.sin(a), cy - radius * math.cos(a), pygame.transform.rotate(img, -th)
        else:
            x, y, img = cx + radius * math.sin(a), cy + radius * math.cos(a), pygame.transform.rotate(img, th)
        s.blit(img, img.get_rect(center=(int(x), int(y))))


def _coin_surface(cid, size):
    sp = COIN_SPECS[cid]
    light, dark = sp["metal"]
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    R = int(size / 2 * sp["scale"]) - 6
    n = sp["sides"]
    pygame.draw.ellipse(s, (0, 0, 0, 55), (cx - int(R * 0.85), cy + int(R * 0.86), int(R * 1.7), int(R * 0.26)))
    if n:
        pts = _poly(cx, cy, R, n)
        pygame.draw.polygon(s, dark, pts)
        rin = int(R * math.cos(math.pi / n)) - 2
    else:
        pygame.draw.circle(s, dark, (cx, cy), R)
        rin = R - 3
    _radial(s, (cx, cy), rin, light, ui.lerp(dark, light, 0.35))
    if not n:                                           # milled edge
        for k in range(72):
            a = k * math.tau / 72
            pygame.draw.line(s, ui.shade(dark, 0.8), (cx + math.cos(a) * R * 0.9, cy + math.sin(a) * R * 0.9),
                             (cx + math.cos(a) * (R - 2), cy + math.sin(a) * (R - 2)), 2)
    value = sp["value"]
    if sp["bi"]:                                        # silver centre inside a brass ring
        ri = int(R * 0.62)
        sl, sd = SILVER
        pygame.draw.circle(s, ui.shade(sd, 0.8), (cx, cy), ri + 3)
        _radial(s, (cx, cy), ri, sl, ui.lerp(sd, sl, 0.4))
        ink, text_r = ui.shade(sd, 0.45), int(R * 0.8)
        big = int(R * (0.55 if len(value) > 1 else 0.8))
    else:
        pygame.draw.circle(s, ui.shade(dark, 0.75), (cx, cy), int(R * 0.84), 2)
        ink, text_r = ui.shade(dark, 0.5), int(R * 0.7)
        big = int(R * (0.6 if len(value) > 1 else 0.85))
    num = ui.text_surface(value, big, ink)
    s.blit(ui.text_surface(value, big, (255, 255, 255)), num.get_rect(center=(cx - 2, cy - 2)))
    s.blit(num, num.get_rect(center=(cx, cy)))
    ring_ink = ui.shade(dark, 0.5)
    _arc_text(s, "INDIA", cx, cy, text_r, max(10, int(R * 0.17)), ring_ink, True)
    _arc_text(s, sp["unit"], cx, cy, text_r, max(10, int(R * 0.17)), ring_ink, False)
    if n:
        pygame.draw.polygon(s, ui.shade(dark, 0.55), _poly(cx, cy, R, n), 4)
    else:
        pygame.draw.circle(s, ui.shade(dark, 0.55), (cx, cy), R, 4)
    pygame.draw.arc(s, (255, 255, 255), (cx - rin + 8, cy - rin + 8, 2 * rin - 16, 2 * rin - 16), 1.9, 2.7, 4)
    return s


def draw_coin(surf, rect, cid):
    rect = pygame.Rect(rect)
    side = min(rect.w, rect.h)
    img = _photo("coins", cid, (side, side))
    if img:
        surf.blit(img, img.get_rect(center=rect.center))
        return
    key = ("coin", cid, side)
    if key not in _cache:
        _cache[key] = _coin_surface(cid, side)
    surf.blit(_cache[key], _cache[key].get_rect(center=rect.center))