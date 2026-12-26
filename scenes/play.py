"""Màn chơi + các lớp phủ: tạm dừng, game over, xác nhận."""
from __future__ import annotations

import pygame

from game import constants as K
from game import storage
from game.app import Game
from game.render import Renderer

from .manager import Scene
from .ui import Menu, MenuItem, dim, draw_banner, draw_text


def new_game(app) -> Game:
    return Game(difficulty=app.settings.difficulty)


class PlayScene(Scene):
    def __init__(self, app, game: Game, resume: bool = False):
        super().__init__(app)
        self.game = game
        self.renderer = Renderer(game.grid.level, app.settings.skin)
        self.waiting = resume            # vừa Continue: đứng yên cho tới khi bấm phím bất kỳ
        self._save_timer = 0.0
        self._over_handled = False

    # ---- lưu ván ----
    def save(self) -> None:
        if not self.game.over:
            storage.save_game(self.game.to_dict())

    def on_quit(self) -> None:
        self.save()

    def on_focus_lost(self) -> None:     # Alt+Tab -> tự tạm dừng
        if not self.waiting and not self.game.over and self.app.top is self:
            self.pause()

    def pause(self) -> None:
        self.save()
        self.app.push(PauseScene(self.app, self))

    # ---- vòng lặp ----
    def handle_event(self, e) -> None:
        if e.type != pygame.KEYDOWN:
            return
        if e.key in (pygame.K_ESCAPE, pygame.K_p):
            self.pause()
            return
        self.waiting = False
        self.game.handle_key(e.key)

    def update(self, dt: float) -> None:
        if self.waiting:
            return
        self.game.update(dt)
        self.renderer.update(dt, self.game)
        if self.game.over:
            if not self._over_handled:
                self._over_handled = True
                rank = storage.add_score(self.game.pacman.score, self.game.level_index + 1)
                storage.clear_game()
                self.app.push(GameOverScene(self.app, self.game.pacman.score, rank))
            return
        if self.game.pacman.started:                       # tự lưu định kỳ -> tắt đột ngột vẫn Continue được
            self._save_timer += dt
            if self._save_timer >= K.AUTOSAVE_INTERVAL:
                self._save_timer = 0.0
                self.save()

    def draw(self, screen) -> None:
        self.renderer.draw(screen, self.game)
        cx = screen.get_width() // 2
        if self.waiting:
            draw_banner(screen, self.app.font, "PRESS ANY KEY", (cx, 150), K.WHITE)
        elif not self.game.pacman.started and not self.game.over:
            draw_banner(screen, self.app.font, "READY!", (cx, K.TOP_MARGIN + 17 * K.TILE), K.YELLOW)


class OverlayScene(Scene):
    """Lớp phủ có menu ở giữa màn hình (map vẫn thấy mờ phía sau)."""
    transparent = True
    title = ""

    def __init__(self, app, items: list[MenuItem], top: int = 120):
        super().__init__(app)
        self.menu = Menu(items, top=top)

    def cancel(self) -> None:
        self.app.pop()

    def handle_event(self, e) -> None:
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.cancel()
        else:
            self.menu.handle_event(e)

    def draw_header(self, screen) -> None:
        draw_text(screen, self.app.title_font, self.title, (screen.get_width() // 2, 70), K.YELLOW)

    def draw(self, screen) -> None:
        dim(screen)
        self.draw_header(screen)
        self.menu.draw(screen, self.app.font)


class PauseScene(OverlayScene):
    title = "PAUSED"

    def __init__(self, app, play: PlayScene):
        self.play = play
        super().__init__(app, [
            MenuItem("RESUME", app.pop),
            MenuItem("RESTART", self._restart),
            MenuItem("MAIN MENU", self._to_menu),
        ])

    def _restart(self) -> None:
        def do():
            self.app.pop()                                   # đóng Pause
            storage.clear_game()
            self.app.replace(PlayScene(self.app, new_game(self.app)))
        self.app.push(ConfirmScene(self.app, "RESTART GAME?", do))

    def _to_menu(self) -> None:
        self.play.save()
        self.app.go_to_menu()


class GameOverScene(OverlayScene):
    title = "GAME OVER"

    def __init__(self, app, score: int, rank: int | None):
        self.score, self.rank = score, rank
        super().__init__(app, [MenuItem("PLAY AGAIN", self._again), MenuItem("MAIN MENU", app.go_to_menu)], top=150)

    def _again(self) -> None:
        self.app.pop()
        self.app.replace(PlayScene(self.app, new_game(self.app)))

    def cancel(self) -> None:
        self.app.go_to_menu()

    def draw_header(self, screen) -> None:
        cx = screen.get_width() // 2
        draw_text(screen, self.app.title_font, self.title, (cx, 60), K.YELLOW)
        draw_text(screen, self.app.font, f"SCORE {self.score}", (cx, 100))
        if self.rank:
            draw_text(screen, self.app.font, f"NEW HIGH SCORE #{self.rank}!", (cx, 118), K.YELLOW)


class ConfirmScene(OverlayScene):
    def __init__(self, app, question: str, on_yes):
        self.question = question

        def yes():
            app.pop()
            on_yes()

        super().__init__(app, [MenuItem("NO", app.pop), MenuItem("YES", yes)], top=135)

    def draw_header(self, screen) -> None:
        draw_text(screen, self.app.font, self.question, (screen.get_width() // 2, 110), K.WHITE)