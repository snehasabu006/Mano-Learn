import math
import random
import sys
from array import array
from pathlib import Path

import pygame

import drawing
import ui
from texts import PHRASES, PRAISE, UI

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

# ---------------------------------------------------------------- settings
BASE = Path(__file__).resolve().parent
AUDIO = BASE / "audio"
WIDTH, HEIGHT, FPS = ui.WIDTH, ui.HEIGHT, 60
QUESTIONS = 5                                         # questions per round
INCLUDE_2000_NOTE = False                             # 2000 note: legal tender but withdrawn from circulation
NOTES = [10, 20, 50, 100, 200, 500] + ([2000] if INCLUDE_2000_NOTE else [])
COINS = ["50p", "1", "2", "5", "10", "20"]


# ---------------------------------------------------------------- audio
def synth(notes, vol=0.35):
    sr, buf = 44100, array("h")
    for freq, dur in notes:
        n = int(sr * dur)
        for i in range(n):
            env = min(1.0, i / (sr * 0.01)) * (1 - i / n)
            t = i / sr
            v = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)
            buf.append(int(32767 * vol * env * v / 1.3))
    return pygame.mixer.Sound(buffer=buf.tobytes())


class Audio:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.queue, self.cache, self.missing = [], {}, set()
        if not self.ok:
            print("No audio device - running silent.")
            return
        pygame.mixer.set_num_channels(8)
        pygame.mixer.set_reserved(2)
        self.voice = pygame.mixer.Channel(0)
        self.fx = pygame.mixer.Channel(1)
        self.sounds = {
            "ding": synth([(784, 0.10), (988, 0.10), (1319, 0.30)]),
            "oops": synth([(330, 0.15), (262, 0.30)], 0.25),
            "pop": synth([(660, 0.04), (880, 0.06)], 0.3),
            "fanfare": synth([(523, 0.12), (659, 0.12), (784, 0.12), (1047, 0.25),
                              (784, 0.12), (1047, 0.12), (1319, 0.5)]),
        }

    def sfx(self, name):
        if self.ok:
            self.fx.play(self.sounds[name])

    def _load(self, key):
        if key not in self.cache:
            path = AUDIO / f"{key}.mp3"
            snd = None
            if path.exists():
                try:
                    snd = pygame.mixer.Sound(str(path))
                except pygame.error as exc:
                    print("Cannot load", path.name, exc)
            elif key not in self.missing:
                self.missing.add(key)
                print(f"Missing {path.name} - run: python make_audio.py")
            self.cache[key] = snd
        return self.cache[key]

    def say(self, *keys, clear=True):
        if not self.ok:
            return
        sounds = [s for k in keys if (s := self._load(k))]
        if clear:
            self.voice.stop()
            self.queue = []
        self.queue.extend(sounds)

    def update(self):
        if self.ok and self.queue and not self.voice.get_busy():
            self.voice.play(self.queue.pop(0))


# ---------------------------------------------------------------- scenes
class Scene:
    def __init__(self, app):
        self.app = app

    def on_enter(self): ...
    def handle_event(self, e): ...
    def update(self, dt): ...
    def draw(self, screen): ...


class Menu(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.t = 0.0

        def mk(i, text, color, target, icon):
            b = ui.Button((70 + i * 400, 250, 340, 370), lambda: self.pick(target), text,
                          color=color, icon=icon, size=50, delay=0.15 * i, bob=6)
            b.phase = i * 1.3
            return b

        self.buttons = [mk(0, UI["m_add"], ui.RED, "add", self.icon_add),
                        mk(1, UI["m_notes"], ui.GREEN, "notes", self.icon_notes),
                        mk(2, UI["m_coins"], ui.BLUE, "coins", self.icon_coins)]

    def pick(self, target):
        self.app.audio.sfx("pop")
        self.app.go(target)

    @staticmethod
    def panel(surf, r):
        pygame.draw.rect(surf, ui.WHITE, (r.x + 20, r.y + 24, r.w - 40, 246), border_radius=22)

    @staticmethod
    def icon_add(surf, r):
        Menu.panel(surf, r)
        drawing.draw_fruit(surf, "apple", (r.x + 85, r.y + 100), 38)
        ui.draw_text(surf, "+", 64, ui.DBLUE, center=(r.centerx, r.y + 100), shadow=False)
        drawing.draw_fruit(surf, "coconut", (r.right - 85, r.y + 100), 38)
        ui.draw_text(surf, "= ?", 70, ui.RED, center=(r.centerx, r.y + 205), shadow=False)

    @staticmethod
    def icon_notes(surf, r):
        Menu.panel(surf, r)
        drawing.draw_note(surf, pygame.Rect(r.x + 50, r.y + 36, 232, 108), 50)
        drawing.draw_note(surf, pygame.Rect(r.x + 58, r.y + 152, 232, 108), 500)

    @staticmethod
    def icon_coins(surf, r):
        Menu.panel(surf, r)
        drawing.draw_coin(surf, pygame.Rect(r.x + 28, r.y + 48, 170, 170), "10")
        drawing.draw_coin(surf, pygame.Rect(r.x + 138, r.y + 82, 170, 170), "5")

    def on_enter(self):
        for b in self.buttons:
            b.reset()
        self.app.audio.say("welcome")

    def handle_event(self, e):
        for b in self.buttons:
            if b.handle(e):
                return

    def update(self, dt):
        self.t += dt

    def draw(self, screen):
        ui.draw_mascot(screen, (130, 110), 68, self.t)
        ui.draw_mascot(screen, (1150, 110), 68, self.t + 1.2)
        ui.draw_text(screen, UI["title"], 84, ui.RED, center=(640, 100), max_w=760)
        ui.draw_text(screen, UI["touch"], 38, ui.DBLUE, center=(640, 185))
        for b in self.buttons:
            b.draw(screen)


class Round(Scene):
    """Shared behaviour: 5 questions, stars, praise, effects, finish screen."""

    def __init__(self, app):
        super().__init__(app)
        self.fx = ui.Effects()
        self.timers, self.t = [], 0.0
        self.q, self.earned, self.star_age = 0, 0, 1.0
        self.finished, self.fin_age, self.fin_burst, self.last_praise = False, 0.0, 0.0, None
        self.btn_home = ui.Button((20, 16, 88, 72), lambda: app.go("menu"), color=ui.BLUE, icon=ui.icon_home)
        self.btn_speak = ui.Button((WIDTH - 108, 16, 88, 72), self.say_prompt, color=ui.GREEN, icon=ui.icon_speaker)
        self.btn_again = ui.Button((290, 520, 350, 92), self.on_enter, UI["again"], color=ui.GREEN, size=40, delay=1.4)
        self.btn_menu = ui.Button((680, 520, 310, 92), lambda: app.go("menu"), UI["menu"], color=ui.BLUE,
                                  size=46, delay=1.6)

    def start_question(self): ...
    def say_prompt(self): ...
    def draw_question(self, screen): ...
    def handle_question_event(self, e): ...
    def update_question(self, dt): ...

    def on_enter(self):
        self.timers, self.q, self.earned, self.star_age = [], 0, 0, 1.0
        self.finished = False
        self.fx.clear()
        self.start_question()

    def schedule(self, delay, fn):
        self.timers.append([delay, fn])

    def question_done(self):
        self.q += 1
        if self.q >= QUESTIONS:
            self.finished, self.fin_age, self.fin_burst = True, 0.0, 0.0
            self.btn_again.reset()
            self.btn_menu.reset()
            self.app.audio.sfx("fanfare")
            self.app.audio.say("all_done")
            self.fx.burst(640, 300, 150)
        else:
            self.start_question()

    def celebrate(self, pos):
        self.earned += 1
        self.star_age = 0.0
        self.fx.burst(pos[0], pos[1])
        self.fx.ring(pos[0], pos[1], ui.GREEN, 170)
        self.fx.ring(pos[0], pos[1], ui.BLUE, 110)
        self.app.audio.sfx("ding")
        key = random.choice([k for k in PRAISE if k != self.last_praise])
        self.last_praise = key
        #self.fx.popup(PHRASES[key][1], 640, 330, random.choice(ui.RGB))
        self.app.audio.say(key)

    def handle_event(self, e):
        if self.finished:
            self.btn_again.handle(e) or self.btn_menu.handle(e)
        elif not (self.btn_home.handle(e) or self.btn_speak.handle(e)):
            self.handle_question_event(e)

    def update(self, dt):
        self.t += dt
        self.star_age += dt
        for tm in self.timers[:]:
            tm[0] -= dt
            if tm[0] <= 0:
                self.timers.remove(tm)
                tm[1]()
        self.fx.update(dt)
        if self.finished:
            self.fin_age += dt
            self.fin_burst += dt
            if self.fin_burst > 1.1:
                self.fin_burst = 0
                self.fx.burst(random.randint(250, 1030), random.randint(150, 330), 60)
        else:
            self.update_question(dt)

    def draw_prompt(self, screen, key, size=44, y=140):
        ui.draw_card(screen, (110, y - 38, 1060, 76), ui.WHITE, radius=38, border=ui.BLUE)
        ui.draw_text(screen, PHRASES[key][1], size, ui.DBLUE, center=(640, y), shadow=False, max_w=1000)

    def draw_header(self, screen):
        self.btn_home.draw(screen)
        self.btn_speak.draw(screen)
        for i in range(QUESTIONS):
            x = 640 + (i - (QUESTIONS - 1) / 2) * 64
            ui.draw_star(screen, (x, 52), 24, (228, 232, 240), (190, 196, 210))
            if i < self.earned:
                k = ui.ease_out_back(self.star_age / 0.5) if i == self.earned - 1 else 1.0
                if k > 0:
                    ui.draw_star(screen, (x, 52), 24 * k, ui.GOLD, ui.GOLD_D, rot=(1 - min(k, 1)) * 2)

    def draw_finish(self, screen):
        ui.draw_card(screen, (230, 96, 820, 540), ui.WHITE, radius=40, border=ui.GREEN)
        ui.draw_text(screen, UI["done"], 72, ui.RED, center=(640, 172), max_w=740)
        ui.draw_mascot(screen, (640, 305), 82, self.t, cheer=True)
        for i in range(QUESTIONS):
            k = ui.ease_out_back((self.fin_age - 0.3 - i * 0.18) / 0.4)
            if k > 0:
                ui.draw_star(screen, (640 + (i - 2) * 84, 445), 30 * k, rot=(1 - min(k, 1)) * 2)
        self.btn_again.draw(screen)
        self.btn_menu.draw(screen)

    def draw(self, screen):
        if self.finished:
            self.draw_finish(screen)
        else:
            self.draw_header(screen)
            self.draw_question(screen)
        self.fx.draw(screen)


# ---------------------------------------------------------------- Activity 1: count and add
LEFT = pygame.Rect(60, 196, 340, 204)
RIGHT = pygame.Rect(480, 196, 340, 204)
RES = pygame.Rect(900, 196, 320, 204)
EQ_Y = 462
BTN_COLORS = [ui.RED, ui.GREEN, ui.BLUE]


def best_grid(rect, n):
    best = None
    for cols in range(1, n + 1):
        rows = math.ceil(n / cols)
        cell = min((rect.w - 24) / cols, (rect.h - 24) / rows, 100)
        if best is None or cell > best[0] + 0.01:
            best = (cell, cols)
    cell, cols = best
    rows = math.ceil(n / cols)
    pos = []
    for i in range(n):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        pos.append((rect.centerx - (in_row - 1) * cell / 2 + c * cell,
                    rect.centery - (rows - 1) * cell / 2 + r * cell))
    return pos, cell


class Fruit:
    def __init__(self, pos, kind, cell, delay):
        self.pos, self.kind, self.r, self.delay = pos, kind, cell * 0.42, delay
        self.n, self.bounce = None, 0.0

    def hit(self, p):
        return math.dist(p, self.pos) < self.r * 1.15

    def draw(self, screen, age):
        k = ui.ease_out_back((age - self.delay) / 0.35)
        if k <= 0:
            return
        off = -math.sin((0.5 - self.bounce) / 0.5 * math.pi) * 22 if self.bounce > 0 else 0
        x, y = self.pos[0], self.pos[1] + off
        drawing.draw_fruit(screen, self.kind, (x, y), self.r * k)
        if self.n:
            c = (int(x + self.r * 0.75), int(y - self.r * 0.75))
            pygame.draw.circle(screen, ui.BLUE, c, int(self.r * 0.5))
            pygame.draw.circle(screen, ui.WHITE, c, int(self.r * 0.5), 3)
            ui.draw_text(screen, str(self.n), int(self.r * 0.8), ui.WHITE, center=c, shadow=False)


class AddScene(Round):
    def start_question(self):
        a = random.randint(1, 9)
        b = random.randint(1, 10 - a)
        self.a, self.b, self.total = a, b, a + b
        self.kind = random.choice(drawing.FRUITS)

        def build(rect, n, base):
            pos, cell = best_grid(rect, n)
            return [Fruit(p, self.kind, cell, base + i * 0.07) for i, p in enumerate(pos)]

        self.fruits = build(LEFT, a, 0.1) + build(RIGHT, b, 0.3)
        self.res_pos, self.res_cell = best_grid(RES, self.total)
        self.count_next, self.state, self.revealed, self.reveal_t, self.wrong = 1, "ask", 0, 0.0, 0
        self.age = 0.0
        self.rev_age = [0.0] * self.total

        t = self.total
        options = random.sample([n for n in range(max(1, t - 3), min(10, t + 3) + 1) if n != t], 2) + [t]
        random.shuffle(options)
        self.buttons = []
        for i, n in enumerate(options):
            btn = ui.Button((640 + (i - 1) * 230 - 80, 556, 160, 124), (lambda n=n: self.choose(n)),
                            str(n), color=BTN_COLORS[i], size=80, delay=0.5 + 0.1 * i)
            btn.value = n
            self.buttons.append(btn)
        self.say_prompt()

    def say_prompt(self):
        self.app.audio.say(f"num_{self.a}", "plus", f"num_{self.b}", "how_many")

    def choose(self, n):
        if self.state != "ask":
            return
        btn = next(b for b in self.buttons if b.value == n)
        if n == self.total:
            self.state = "reveal"
            for b in self.buttons:
                b.pulse = False
            self.celebrate(RES.center)
        else:
            btn.enabled = False
            btn.shake = 0.5
            self.wrong += 1
            self.app.audio.sfx("oops")
            self.app.audio.say("try_again")
            if self.wrong >= 2:                       # gentle hint
                for b in self.buttons:
                    b.pulse = b.value == self.total

    def handle_question_event(self, e):
        for b in self.buttons:
            if b.handle(e):
                return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for f in self.fruits:
                if f.n is None and f.hit(e.pos):
                    f.n, f.bounce = self.count_next, 0.5
                    self.count_next += 1
                    self.fx.ring(f.pos[0], f.pos[1], ui.BLUE, 60)
                    self.app.audio.say(f"num_{f.n}")
                    break

    def update_question(self, dt):
        self.age += dt
        for f in self.fruits:
            f.bounce = max(0.0, f.bounce - dt)
        for b in self.buttons:
            b.update(dt)
        for i in range(self.revealed):
            self.rev_age[i] += dt
        if self.state == "reveal":
            self.reveal_t += dt
            if self.reveal_t > 0.2:
                self.reveal_t = 0
                self.revealed += 1
                self.app.audio.sfx("pop")
                if self.revealed >= self.total:
                    self.state = "wait"
                    self.schedule(1.9, self.question_done)

    def draw_question(self, screen):
        self.draw_prompt(screen, "how_many", 50)
        for rect, col in ((LEFT, ui.RED), (RIGHT, ui.GREEN), (RES, ui.BLUE)):
            ui.draw_card(screen, rect, ui.WHITE, border=col)
        for f in self.fruits:
            f.draw(screen, self.age)
        for i, p in enumerate(self.res_pos):
            if i < self.revealed:
                drawing.draw_fruit(screen, self.kind, p, self.res_cell * 0.42 * ui.ease_out_back(self.rev_age[i] / 0.3))
            else:
                pygame.draw.circle(screen, (214, 226, 244), (int(p[0]), int(p[1])), int(self.res_cell * 0.36), 3)
        ui.draw_text(screen, "+", 84, ui.DBLUE, center=(440, 298), shadow=False)
        ui.draw_text(screen, "=", 84, ui.DBLUE, center=(860, 298), shadow=False)

        shown = [(LEFT.centerx, str(self.a), ui.RED), (RIGHT.centerx, str(self.b), ui.GREEN),
                 (RES.centerx, str(self.total) if self.state != "ask" else "?", ui.BLUE)]
        for x, txt, col in shown:
            ui.draw_card(screen, (x - 65, EQ_Y - 38, 130, 76), ui.WHITE, 22, col)
            ui.draw_text(screen, txt, 62, ui.shade(col, 0.75), center=(x, EQ_Y), shadow=False)
        ui.draw_text(screen, "+", 56, ui.DBLUE, center=(440, EQ_Y), shadow=False)
        ui.draw_text(screen, "=", 56, ui.DBLUE, center=(860, EQ_Y), shadow=False)
        if self.state == "ask":
            ui.draw_text(screen, PHRASES["tap_count"][1], 28, ui.DBLUE, center=(640, 528), shadow=False, max_w=800)
        for b in self.buttons:
            b.draw(screen)


# ---------------------------------------------------------------- Activities 2 & 3: tick the right one
class TickQuiz(Round):
    ALL, N, PREFIX = [], 4, ""
    TICK_H, PAD = 52, 14

    def draw_item(self, surf, rect, item): ...
    def layout(self): ...

    def start_question(self):
        prev = getattr(self, "target", None)
        self.target = random.choice([x for x in self.ALL if x != prev])
        others = random.sample([x for x in self.ALL if x != self.target], self.N - 1)
        self.items = others + [self.target]
        random.shuffle(self.items)
        self.rects = self.layout()
        p = self.PAD
        self.cards = [pygame.Rect(r.x - p, r.y - p, r.w + 2 * p, r.h + 2 * p + self.TICK_H) for r in self.rects]
        self.status = ["normal"] * self.N
        self.shake = [0.0] * self.N
        self.wrong, self.locked, self.hint, self.q_age = 0, False, False, 0.0
        self.say_prompt()

    def key(self):
        return f"{self.PREFIX}_{self.target}"

    def say_prompt(self):
        self.app.audio.say(self.key())

    def handle_question_event(self, e):
        if self.locked or e.type != pygame.MOUSEBUTTONDOWN or e.button != 1:
            return
        for i, card in enumerate(self.cards):
            if card.collidepoint(e.pos) and self.status[i] == "normal":
                self.choose(i)
                return

    def choose(self, i):
        if self.items[i] == self.target:
            self.status[i] = "right"
            self.locked = True
            self.celebrate(self.cards[i].center)
            self.schedule(2.3, self.question_done)
        else:
            self.status[i] = "wrong"
            self.shake[i] = 0.5
            self.wrong += 1
            self.app.audio.sfx("oops")
            self.app.audio.say("try_again")
            if self.wrong >= 2:
                self.hint = True

    def update_question(self, dt):
        self.q_age += dt
        self.shake = [max(0.0, s - dt) for s in self.shake]

    def draw_question(self, screen):
        self.draw_prompt(screen, self.key(), 44)
        mouse = ui.mouse()
        for i, item in enumerate(self.items):
            k = ui.ease_out_back((self.q_age - i * 0.12) / 0.45)
            if k <= 0.02:
                continue
            base = self.cards[i]
            off = int(math.sin(self.shake[i] * 50) * 12) if self.shake[i] > 0 else 0
            scale = k
            if self.status[i] == "normal" and base.collidepoint(mouse):
                scale *= 1.05
            if self.status[i] == "right":
                scale *= 1 + 0.05 * math.sin(self.t * 7)
            if self.hint and item == self.target and self.status[i] == "normal":
                scale *= 1 + 0.06 * math.sin(self.t * 8)

            tmp = pygame.Surface((base.w + 20, base.h + 30), pygame.SRCALPHA)
            lc = pygame.Rect(10, 6, base.w, base.h)
            border = ui.GREEN if self.status[i] == "right" else ui.BLUE
            ui.draw_card(tmp, lc, ui.WHITE, border=border)
            box = pygame.Rect(0, 0, 150, 40)
            box.center = (lc.centerx, lc.bottom - (self.PAD + self.TICK_H) // 2)
            pygame.draw.rect(tmp, ui.DBLUE, box, 4, border_radius=14)
            if self.status[i] == "right":
                ui.draw_check(tmp, box.center, 18, width=9)
            local = self.rects[i].move(10 - base.x, 6 - base.y)
            self.draw_item(tmp, local, item)
            if self.status[i] == "wrong":
                tmp.set_alpha(110)
            if abs(scale - 1) > 0.005:
                tmp = pygame.transform.smoothscale(
                    tmp, (max(1, int(tmp.get_width() * scale)), max(1, int(tmp.get_height() * scale))))
            screen.blit(tmp, tmp.get_rect(center=(base.centerx + off, base.centery + 8)))


class NotesScene(TickQuiz):
    ALL, N, PREFIX = NOTES, 4, "note"

    def draw_item(self, surf, rect, item):
        drawing.draw_note(surf, rect, item)

    def layout(self):
        w, h = 340, 158
        cw, ch = w + 2 * self.PAD, h + 2 * self.PAD + self.TICK_H
        x0 = (WIDTH - (2 * cw + 56)) // 2
        return [pygame.Rect(x0 + (i % 2) * (cw + 56) + self.PAD, 200 + (i // 2) * (ch + 12) + self.PAD, w, h)
                for i in range(4)]


class CoinsScene(TickQuiz):
    ALL, N, PREFIX = COINS, 3, "coin"

    def draw_item(self, surf, rect, item):
        drawing.draw_coin(surf, rect, item)

    def layout(self):
        s = 250
        cw = s + 2 * self.PAD
        x0 = (WIDTH - (3 * cw + 100)) // 2
        return [pygame.Rect(x0 + i * (cw + 50) + self.PAD, 250 + self.PAD, s, s) for i in range(3)]


# ---------------------------------------------------------------- app
class App:
    def __init__(self):
        pygame.display.set_caption("നമുക്ക് പഠിക്കാം")
        self.fullscreen = False
        pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        self.canvas = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.audio = Audio()
        self.background = ui.Background()
        self.scenes = {"menu": Menu(self), "add": AddScene(self),
                       "notes": NotesScene(self), "coins": CoinsScene(self)}
        self.name, self.next = "menu", None
        self.scene = self.scenes["menu"]
        self.fade, self.fade_dir = 1.0, -1
        self.scene.on_enter()

    def go(self, name):
        if self.fade_dir != 1:
            self.next, self.fade_dir = name, 1

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

    @staticmethod
    def quit():
        pygame.quit()
        sys.exit()

    @staticmethod
    def map_event(e):
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            p = ui.to_canvas(e.pos)
            d = dict(e.dict)
            d["pos"] = (int(p[0]), int(p[1]))
            return pygame.event.Event(e.type, d)
        return e

    def update_fade(self, dt):
        if not self.fade_dir:
            return
        self.fade += self.fade_dir * dt * 4.5
        if self.fade_dir == 1 and self.fade >= 1:
            self.fade = 1.0
            self.name = self.next
            self.scene = self.scenes[self.name]
            self.scene.on_enter()
            self.fade_dir = -1
        elif self.fade_dir == -1 and self.fade <= 0:
            self.fade, self.fade_dir = 0.0, 0

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = min(clock.tick(FPS) / 1000, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.quit()
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    if self.name == "menu":
                        self.quit()
                    self.go("menu")
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif not self.fade_dir:
                    self.scene.handle_event(self.map_event(e))

            self.audio.update()
            self.update_fade(dt)
            self.scene.update(dt)

            win = pygame.display.get_surface()
            ww, wh = win.get_size()
            s = min(ww / WIDTH, wh / HEIGHT)
            sw, sh = int(WIDTH * s), int(HEIGHT * s)
            ui.view.scale = sw / WIDTH
            ui.view.ox, ui.view.oy = (ww - sw) // 2, (wh - sh) // 2

            self.background.draw(win)
            self.canvas.fill((255, 255, 255, 0))
            self.scene.draw(self.canvas)
            if sw == WIDTH and sh == HEIGHT:
                win.blit(self.canvas, (ui.view.ox, ui.view.oy))
            else:
                win.blit(pygame.transform.smoothscale(self.canvas, (sw, sh)), (ui.view.ox, ui.view.oy))
            if self.fade > 0:
                veil = pygame.Surface((ww, wh))
                veil.fill((235, 246, 255))
                veil.set_alpha(int(255 * min(1.0, self.fade)))
                win.blit(veil, (0, 0))
            pygame.display.flip()


if __name__ == "__main__":
    App().run()