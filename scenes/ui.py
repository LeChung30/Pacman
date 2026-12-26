"""Thành phần giao diện dùng chung: vẽ chữ, menu, nền hoạt hình Pacman đuổi ma."""
from __future__ import annotations

from typing import Callable

import pygame

from game import constants as K
from game.assets import load_ghost_sprites, load_pacman_sprites
from game.direction import Direction


def draw_text(screen, font, text, pos, color=K.WHITE, anchor="midtop") -> pygame.Rect:
    img = font.render(text, False, color)
    rect = img.get_rect(**{anchor: pos})
    screen.blit(img, rect)
    return rect


def draw_banner(screen, font, text, pos, color=K.YELLOW, anchor="midtop") -> None:
    """Chữ có nền đen phía sau để đọc được trên map."""
    img = font.render(text, False, color)
    rect = img.get_rect(**{anchor: pos})
    pygame.draw.rect(screen, K.BLACK, rect.inflate(8, 4))
    screen.blit(img, rect)


def dim(screen, alpha: int = 195) -> None:
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, alpha))
    screen.blit(overlay, (0, 0))


class MenuItem:
    def __init__(self, label: str | Callable[[], str], on_select: Callable | None = None,
                 on_change: Callable[[int], None] | None = None):
        self.label, self.on_select, self.on_change = label, on_select, on_change

    def text(self) -> str:
        return self.label() if callable(self.label) else self.label


class Menu:
    """Danh sách lựa chọn: ↑↓/W/S chọn, ←→/A/D đổi giá trị, Enter/Space xác nhận, chuột di/nhấp."""

    def __init__(self, items: list[MenuItem], top: int, spacing: int = 16):
        self.items, self.top, self.spacing = items, top, spacing
        self.selected = 0
        self._rects: list[pygame.Rect] = []

    def _move(self, delta: int) -> None:
        if self.items:
            self.selected = (self.selected + delta) % len(self.items)

    def _activate(self) -> None:
        item = self.items[self.selected]
        if item.on_select:
            item.on_select()

    def handle_event(self, e: pygame.event.Event) -> None:
        if not self.items:
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self._move(-1)
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self._move(1)
            elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                item = self.items[self.selected]
                if item.on_change:
                    item.on_change(-1 if e.key in (pygame.K_LEFT, pygame.K_a) else 1)
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate()
        elif e.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self._rects):
                if r.collidepoint(e.pos):
                    self.selected = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self._rects):
                if r.collidepoint(e.pos):
                    self.selected = i
                    self._activate()

    def draw(self, screen, font) -> None:
        cx = screen.get_width() // 2
        self._rects = []
        for i, item in enumerate(self.items):
            selected = i == self.selected
            rect = draw_text(screen, font, item.text(), (cx, self.top + i * self.spacing),
                             K.YELLOW if selected else K.WHITE)
            self._rects.append(rect.inflate(24, 6))
            if selected:                                  # mũi tên chỉ mục đang chọn
                x, y = rect.left - 8, rect.centery
                pygame.draw.polygon(screen, K.YELLOW, [(x, y - 3), (x, y + 3), (x + 4, y)])


class Chase:
    """Nền hoạt hình: Pacman chạy ngang màn hình, 4 con ma đuổi theo sau."""

    def __init__(self, skin: str):
        self.skin = skin
        self.pacman = load_pacman_sprites(skin)
        self.ghosts = [load_ghost_sprites(name) for name in K.GHOSTS]
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, screen, y: int) -> None:
        span = screen.get_width() + 150
        x = (self.t * 45) % span - 75
        img = self.pacman.walk[Direction.RIGHT.index][int(self.t / 0.1) % 4]
        screen.blit(img, img.get_rect(center=(x, y)))
        for i, g in enumerate(self.ghosts):
            gimg = g.walk[Direction.RIGHT.index][int(self.t / 0.125) % 2]
            screen.blit(gimg, gimg.get_rect(center=(x - 22 - i * 17, y)))