"""Menu chính, cài đặt, chọn skin, bảng điểm cao."""
from __future__ import annotations

import pygame

from game import constants as K
from game import storage
from game.app import Game, load_saved_game
from game.assets import load_pacman_sprites
from game.direction import Direction

from .manager import Scene
from .play import ConfirmScene, PlayScene, new_game
from .ui import Chase, Menu, MenuItem, draw_text


class MainMenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.chase: Chase | None = None
        self.saved: Game | None = None
        self.best = 0
        self.menu = Menu([], top=118)
        self.on_resume()

    def on_resume(self) -> None:
        app = self.app
        self.saved = load_saved_game()                    # có ván dở thì mới hiện CONTINUE
        self.best = storage.best_score()
        if self.chase is None or self.chase.skin != app.settings.skin:
            self.chase = Chase(app.settings.skin)
        items = []
        if self.saved:
            items.append(MenuItem("CONTINUE", self._continue))
        items += [
            MenuItem("NEW GAME", self._new_game),
            MenuItem("SKINS", lambda: app.push(SkinScene(app))),
            MenuItem("HIGH SCORES", lambda: app.push(ScoresScene(app))),
            MenuItem("SETTINGS", lambda: app.push(SettingsScene(app))),
            MenuItem("QUIT", app.quit),
        ]
        self.menu.items, self.menu.selected = items, 0

    def _continue(self) -> None:
        game, self.saved = self.saved, None
        self.app.push(PlayScene(self.app, game, resume=True))

    def _new_game(self) -> None:
        def start():
            storage.clear_game()
            self.app.push(PlayScene(self.app, new_game(self.app)))
        if self.saved:
            self.app.push(ConfirmScene(self.app, "ERASE SAVED GAME?", start))
        else:
            start()

    def handle_event(self, e) -> None:
        self.menu.handle_event(e)

    def update(self, dt: float) -> None:
        self.chase.update(dt)

    def draw(self, screen) -> None:
        screen.fill(K.BLACK)
        w = screen.get_width() // 2
        draw_text(screen, self.app.title_font, "PACMAN", (w, 22), K.YELLOW)
        draw_text(screen, self.app.font, f"HIGH SCORE {self.best}", (w, 52))
        self.chase.draw(screen, 84)
        self.menu.draw(screen, self.app.font)
        draw_text(screen, self.app.font, "ARROWS + ENTER", (w, screen.get_height() - 14))


class SettingsScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        s = app.settings
        order = list(K.DIFFICULTIES)

        def cycle(delta: int = 1) -> None:
            s.difficulty = order[(order.index(s.difficulty) + delta) % len(order)]
            s.save()

        def toggle(delta: int = 1) -> None:
            app.set_fullscreen(not app.fullscreen)

        self.menu = Menu([
            MenuItem(lambda: f"FULLSCREEN: {'ON' if app.fullscreen else 'OFF'}", toggle, toggle),
            MenuItem(lambda: f"DIFFICULTY: {s.difficulty.upper()}", cycle, cycle),
            MenuItem(lambda: f"SKIN: {s.skin.upper()}", lambda: app.push(SkinScene(app))),
            MenuItem("BACK", app.pop),
        ], top=96)

    def handle_event(self, e) -> None:
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.pop()
        else:
            self.menu.handle_event(e)

    def draw(self, screen) -> None:
        screen.fill(K.BLACK)
        w = screen.get_width() // 2
        draw_text(screen, self.app.title_font, "SETTINGS", (w, 22), K.YELLOW)
        self.menu.draw(screen, self.app.font)
        draw_text(screen, self.app.font, "DIFFICULTY APPLIES", (w, 200), (150, 150, 150))
        draw_text(screen, self.app.font, "TO NEW GAMES", (w, 214), (150, 150, 150))
        draw_text(screen, self.app.font, "F11 FULLSCREEN", (w, screen.get_height() - 14), (150, 150, 150))


class SkinScene(Scene):
    """←/→ đổi skin (xem trước Pacman đang đi), Enter chọn, Esc quay lại không đổi."""
    PREVIEW_SCALE = 6
    DIRECTIONS = (Direction.RIGHT, Direction.DOWN, Direction.LEFT, Direction.UP)

    def __init__(self, app):
        super().__init__(app)
        self.skins = app.skins
        self.index = self.skins.index(app.settings.skin) if app.settings.skin in self.skins else 0
        self._cache: dict[str, object] = {}
        self.t = 0.0
        self._arrows: dict[int, pygame.Rect] = {}

    def _sprites(self, name: str):
        if name not in self._cache:
            self._cache[name] = load_pacman_sprites(name)
        return self._cache[name]

    def _shift(self, delta: int) -> None:
        self.index = (self.index + delta) % len(self.skins)

    def _select(self) -> None:
        self.app.settings.skin = self.skins[self.index]
        self.app.settings.save()
        self.app.pop()

    def handle_event(self, e) -> None:
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_LEFT, pygame.K_a):
                self._shift(-1)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self._shift(1)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._select()
            elif e.key == pygame.K_ESCAPE:
                self.app.pop()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self._arrows.get(-1) and self._arrows[-1].collidepoint(e.pos):
                self._shift(-1)
            elif self._arrows.get(1) and self._arrows[1].collidepoint(e.pos):
                self._shift(1)
            elif pygame.Rect(40, 80, 144, 100).collidepoint(e.pos):
                self._select()

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, screen) -> None:
        screen.fill(K.BLACK)
        w = screen.get_width() // 2
        name = self.skins[self.index]
        spr = self._sprites(name)
        draw_text(screen, self.app.title_font, "SKINS", (w, 22), K.YELLOW)

        d = self.DIRECTIONS[int(self.t / 1.2) % 4]             # xoay hướng nhìn để xem đủ 4 phía
        img = spr.walk[d.index][int(self.t / 0.1) % 4]
        big = pygame.transform.scale(img, (img.get_width() * self.PREVIEW_SCALE, img.get_height() * self.PREVIEW_SCALE))
        screen.blit(big, big.get_rect(center=(w, 118)))

        left = draw_text(screen, self.app.font, "<", (w - 80, 112), K.YELLOW, "midtop").inflate(16, 16)
        right = draw_text(screen, self.app.font, ">", (w + 80, 112), K.YELLOW, "midtop").inflate(16, 16)
        self._arrows = {-1: left, 1: right}
        draw_text(screen, self.app.font, name.upper(), (w, 170), K.WHITE)
        draw_text(screen, self.app.font, f"{self.index + 1} / {len(self.skins)}", (w, 186), (150, 150, 150))
        if name == self.app.settings.skin:
            draw_text(screen, self.app.font, "IN USE", (w, 202), K.YELLOW)
        draw_text(screen, self.app.font, "ENTER SELECT  ESC BACK", (w, screen.get_height() - 14), (150, 150, 150))


class ScoresScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.scores = storage.load_scores()

    def handle_event(self, e) -> None:
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_BACKSPACE):
            self.app.pop()
        elif e.type == pygame.MOUSEBUTTONDOWN:
            self.app.pop()

    def draw(self, screen) -> None:
        screen.fill(K.BLACK)
        w = screen.get_width() // 2
        draw_text(screen, self.app.title_font, "HIGH SCORES", (w, 22), K.YELLOW)
        if not self.scores:
            draw_text(screen, self.app.font, "NO SCORES YET", (w, 110), (150, 150, 150))
        for i, e in enumerate(self.scores):
            y = 64 + i * 16
            color = K.YELLOW if i == 0 else K.WHITE
            draw_text(screen, self.app.font, f"{i + 1:>2}.", (30, y), color, "topleft")
            draw_text(screen, self.app.font, str(e["score"]), (92, y), color, "topright")
            draw_text(screen, self.app.font, f"LV{e['level']}", (110, y), color, "topleft")
            draw_text(screen, self.app.font, e["date"][2:], (170, y), (150, 150, 150), "topleft")
        draw_text(screen, self.app.font, "ESC BACK", (w, screen.get_height() - 14), (150, 150, 150))