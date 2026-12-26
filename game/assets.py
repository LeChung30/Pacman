"""Tải và cắt asset (ảnh, sprite sheet, font) + animation theo thời gian thực (giây)."""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from .direction import Direction
from .paths import ASSET_DIR


def load_image(rel: str, ext: str = "png") -> pygame.Surface:
    """rel tính từ assets/images, ví dụ 'pacman/default/walk'."""
    surf = pygame.image.load(str(ASSET_DIR / "images" / f"{rel}.{ext}"))
    return surf.convert_alpha() if pygame.display.get_surface() else surf


def load_font(name: str, size: int) -> pygame.font.Font:
    return pygame.font.Font(str(ASSET_DIR / "fonts" / f"{name}.ttf"), size)


def slice_strip(sheet: pygame.Surface, size: tuple[int, int]) -> tuple[pygame.Surface, ...]:
    """Cắt 1 dải ngang thành các khung hình (w, h)."""
    w, h = size
    n = sheet.get_width() // w
    if n == 0:
        raise ValueError("Sprite sheet rỗng hoặc sai kích thước")
    return tuple(sheet.subsurface((i * w, 0, w, h)) for i in range(n))


def slice_rows(sheet: pygame.Surface, size: tuple[int, int]) -> tuple[tuple[pygame.Surface, ...], ...]:
    """Cắt sheet nhiều hàng; hàng i ứng với Direction thứ i (RIGHT, DOWN, LEFT, UP)."""
    w, h = size
    rows = sheet.get_height() // h
    if rows < len(Direction):
        raise ValueError("Sprite sheet cần ít nhất 4 hàng (RIGHT, DOWN, LEFT, UP)")
    return tuple(slice_strip(sheet.subsurface((0, r * h, sheet.get_width(), h)), size) for r in range(rows))


class Animation:
    """Animation đơn giản chạy theo dt (giây)."""

    def __init__(self, frames, step: float = 0.125, loop: bool = True):
        self.frames, self.step, self.loop = frames, step, loop
        self.index, self._t, self.finished = 0, 0.0, False

    @property
    def current(self) -> pygame.Surface:
        return self.frames[self.index]

    def update(self, dt: float) -> None:
        if self.finished:
            return
        self._t += dt
        while self._t >= self.step:
            self._t -= self.step
            if self.index == len(self.frames) - 1 and not self.loop:
                self.finished, self._t = True, 0.0
                return
            self.index = (self.index + 1) % len(self.frames)

    def reset(self) -> None:
        self.index, self._t, self.finished = 0, 0.0, False


class DirectionalAnimation:
    """Mỗi hướng một hàng khung hình, dùng chung chỉ số khung (như SpriteSheetAnimator của repo mẫu)."""

    def __init__(self, rows, step: float = 0.125):
        self.rows = rows
        self._anim = Animation(rows[0], step)

    def update(self, dt: float) -> None:
        self._anim.update(dt)

    def reset(self) -> None:
        self._anim.reset()

    def image(self, d: Direction) -> pygame.Surface:
        return self.rows[d.index][self._anim.index]


@dataclass
class PacmanSprites:
    walk: tuple    # tuple[hàng][khung] 13x13
    dead: tuple    # tuple[khung] 15x15
    aura: pygame.Surface


def load_pacman_sprites(skin: str = "default") -> PacmanSprites:
    return PacmanSprites(
        walk=slice_rows(load_image(f"pacman/{skin}/walk"), (13, 13)),
        dead=slice_strip(load_image(f"pacman/{skin}/dead"), (15, 15)),
        aura=load_image(f"pacman/{skin}/aura"),
    )


def load_map_tiles() -> tuple[pygame.Surface, ...]:
    """32 ô 8x8; ô id n ở vị trí n-1 (id 32 là ô trong suốt)."""
    tiles = slice_strip(load_image("other/map"), (8, 8))
    if len(tiles) != 32:
        raise ValueError("map.png phải có đúng 32 ô")
    return tiles


def recolor_frightened(frame: pygame.Surface) -> pygame.Surface:
    """Tạo bản nhấp nháy: thân xanh -> trắng, mặt hồng -> đỏ (asset gốc chỉ có bản xanh)."""
    out = frame.copy()
    for x in range(out.get_width()):
        for y in range(out.get_height()):
            r, g, b, a = out.get_at((x, y))
            if a == 0:
                continue
            if b > 200 and r < 120:
                out.set_at((x, y), (255, 255, 255, a))
            elif r > 200:
                out.set_at((x, y), (255, 0, 0, a))
    return out


@dataclass
class GhostSprites:
    walk: tuple          # tuple[hàng][khung] 14x14, 2 khung mỗi hướng
    eaten: tuple         # tuple[hàng][khung] 12x12 (mắt ma), hàng theo Direction
    frightened: tuple    # 2 khung 14x14, xanh
    frightened_flash: tuple  # 2 khung 14x14, trắng
    aura: pygame.Surface


def load_ghost_sprites(name: str) -> GhostSprites:
    frightened = slice_strip(load_image("ghost/frightened_1"), (14, 14))
    return GhostSprites(
        walk=slice_rows(load_image(f"ghost/{name}/walk"), (14, 14)),
        eaten=slice_rows(load_image("ghost/eaten"), (12, 12)),
        frightened=frightened,
        frightened_flash=tuple(recolor_frightened(f) for f in frightened),
        aura=load_image(f"ghost/{name}/aura"),
    )