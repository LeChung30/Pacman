"""Quản lý scene (ngăn xếp): menu, đang chơi, tạm dừng... Mỗi scene tự xử lý sự kiện/cập nhật/vẽ."""
from __future__ import annotations

import pygame

from game import constants as K
from game import storage
from game.assets import load_font
from game.paths import ASSET_DIR
from game.skins import list_skins


class Scene:
    transparent = False   # True: scene bên dưới vẫn được vẽ (dùng cho lớp phủ như tạm dừng)

    def __init__(self, app: "App"):
        self.app = app

    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, screen: pygame.Surface) -> None: ...
    def on_resume(self) -> None: ...        # scene này lại ở trên cùng sau khi scene phía trên bị đóng
    def on_focus_lost(self) -> None: ...    # cửa sổ mất focus (Alt+Tab)
    def on_quit(self) -> None: ...          # game sắp thoát (đóng cửa sổ / lỗi) -> lưu dữ liệu ở đây


class App:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.scenes: list[Scene] = []
        self.running = True
        self.skins = list_skins()
        self.settings = storage.Settings.load(self.skins)
        self.font = load_font("default", 10)
        self.title_font = load_font("title", 24)
        self.fullscreen = bool(screen.get_flags() & pygame.FULLSCREEN)

    # ---- quản lý scene ----
    @property
    def top(self) -> Scene | None:
        return self.scenes[-1] if self.scenes else None

    def push(self, scene: Scene) -> None:
        self.scenes.append(scene)

    def pop(self) -> None:
        if self.scenes:
            self.scenes.pop()
        if self.scenes:
            self.scenes[-1].on_resume()

    def replace(self, scene: Scene) -> None:
        if self.scenes:
            self.scenes[-1] = scene
        else:
            self.scenes.append(scene)

    def go_to_menu(self) -> None:
        from .menu import MainMenuScene
        self.scenes = [MainMenuScene(self)]

    def quit(self) -> None:
        self.running = False

    def set_fullscreen(self, on: bool) -> None:
        if on != self.fullscreen:
            pygame.display.toggle_fullscreen()
            self.fullscreen = on
        self.settings.fullscreen = on
        self.settings.save()

    # ---- vòng lặp ----
    def step(self, events, dt: float) -> None:
        """Xử lý 1 khung hình (tách riêng để test được mà không cần cửa sổ thật)."""
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                self.set_fullscreen(not self.fullscreen)
            elif e.type == pygame.WINDOWFOCUSLOST:
                if self.top:
                    self.top.on_focus_lost()
            elif self.top:
                self.top.handle_event(e)
        if self.top:
            self.top.update(dt)
        self.draw()

    def draw(self) -> None:
        if not self.scenes:
            return
        start = len(self.scenes) - 1
        while start > 0 and self.scenes[start].transparent:
            start -= 1
        for scene in self.scenes[start:]:
            scene.draw(self.screen)

    def run(self) -> None:
        try:
            while self.running and self.scenes:
                dt = min(self.clock.tick(K.FPS) / 1000.0, 0.05)
                self.step(pygame.event.get(), dt)
                pygame.display.flip()
        finally:
            for scene in reversed(self.scenes):   # kể cả khi lỗi cũng cố lưu ván
                scene.on_quit()


def run(start_level: int | str | None = None) -> None:
    from game.app import Game
    from game.map_loader import available_levels, load_level
    from game.render import screen_size
    from .menu import MainMenuScene
    from .play import PlayScene

    pygame.init()
    settings = storage.Settings.load(list_skins())
    size = screen_size(load_level(available_levels()[0]))
    flags = pygame.SCALED | (pygame.FULLSCREEN if settings.fullscreen else 0)
    screen = pygame.display.set_mode(size, flags)
    pygame.display.set_caption("Pacman Py")
    try:
        pygame.display.set_icon(pygame.image.load(str(ASSET_DIR / "images" / "ico.png")))
    except (pygame.error, FileNotFoundError):
        pass

    app = App(screen)
    if start_level is not None:                         # python main.py 3 -> vào thẳng map 3 (tiện khi dev)
        app.push(PlayScene(app, Game(start_level, difficulty=app.settings.difficulty)))
    else:
        app.push(MainMenuScene(app))
    app.run()
    pygame.quit()