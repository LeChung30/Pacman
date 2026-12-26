"""Chỉ ĐỌC state rồi vẽ. Không đổi logic game ở đây."""
from __future__ import annotations
from .direction import Direction

import pygame

from . import constants as K
from .assets import (Animation, DirectionalAnimation, load_font, load_ghost_sprites, load_map_tiles,
                     load_pacman_sprites)
from .ghost import GhostState
from .map_loader import LevelData


def screen_size(level_or_grid) -> tuple[int, int]:
    return level_or_grid.width * K.TILE, K.TOP_MARGIN + level_or_grid.height * K.TILE + K.BOTTOM_MARGIN


def cell_center(x: float, y: float) -> tuple[int, int]:
    """Toạ độ ô (số thực, góc trên-trái) -> pixel tâm ô trên màn hình."""
    return round(x * K.TILE + K.TILE / 2), round(K.TOP_MARGIN + y * K.TILE + K.TILE / 2)


class Renderer:
    def __init__(self, level: LevelData, skin: str = K.DEFAULT_SKIN):
        self.level = level
        self.sprites = load_pacman_sprites(skin)
        self.ghost_sprites = {name: load_ghost_sprites(name) for name in K.GHOSTS}
        self.font = load_font("default", 10)
        self.map_surface = self._build_map_surface()
        self.reset()

    def reset(self) -> None:
        self.clock = 0.0
        self.walk = DirectionalAnimation(self.sprites.walk, K.WALK_FRAME_TIME)
        self.dead_anim = Animation(self.sprites.dead, step=0.125, loop=False)

    def _build_map_surface(self) -> pygame.Surface:
        tiles = load_map_tiles()
        surf = pygame.Surface((self.level.width * K.TILE, self.level.height * K.TILE))
        for r, row in enumerate(self.level.tiles):
            for c, tile_id in enumerate(row):
                surf.blit(tiles[tile_id - 1], (c * K.TILE, r * K.TILE))
        return surf

    def update(self, dt: float, game) -> None:
        self.clock += dt
        p = game.pacman
        if p.dead:
            self.dead_anim.update(dt)
            return
        self.dead_anim.reset()
        if p.is_moving:
            self.walk.update(dt)
        else:
            self.walk.reset()

    def draw(self, screen: pygame.Surface, game) -> None:
        if game.grid.level is not self.level:            # sang màn mới -> dựng lại ảnh map
            self.level = game.grid.level
            self.map_surface = self._build_map_surface()
        screen.fill(K.BLACK)
        screen.blit(self.map_surface, (0, K.TOP_MARGIN))
        self._draw_items(screen, game.grid)
        if not game.pacman.dead:                 # ma biến mất khi Pacman chết (như bản gốc)
            for ghost in game.ghosts:
                self._draw_ghost(screen, ghost)
        self._draw_pacman(screen, game.pacman)
        self._draw_hud(screen, game)

    def _blit_wrapped(self, screen, img, aura, center) -> None:
        width = screen.get_width()
        for i in (-1, 0, 1):                     # vẽ thêm 2 bên để thấy nhân vật chui qua đường hầm
            c = (center[0] + i * width, center[1])
            if aura is not None:
                screen.blit(aura, aura.get_rect(center=c))
            screen.blit(img, img.get_rect(center=c))

    def _draw_items(self, screen, grid) -> None:
        blink_on = int(self.clock / K.ENERGIZER_BLINK) % 2 == 0
        for r in range(grid.height):
            for c in range(grid.width):
                ch = grid.item((c, r))
                if ch == ".":
                    pygame.draw.circle(screen, K.WHITE, cell_center(c, r), 1)
                elif ch == "o" and blink_on:
                    pygame.draw.circle(screen, K.WHITE, cell_center(c, r), 3)

    def _draw_pacman(self, screen, p) -> None:
        center = cell_center(*p.position)
        if p.dead:
            img = self.dead_anim.current
        else:
            img = self.walk.image(p.facing)
        self._blit_wrapped(screen, img, self.sprites.aura, center)

    def _draw_ghost(self, screen, ghost) -> None:
        spr = self.ghost_sprites[ghost.name]
        frame = int(self.clock / K.GHOST_FRAME_TIME) % 2
        aura = spr.aura
        if ghost.state is GhostState.FRIGHTENED:
            flash = ghost.fright_timer < K.FRIGHT_FLASH_TIME and int(self.clock / K.FRIGHT_FLASH_STEP) % 2 == 1
            img = (spr.frightened_flash if flash else spr.frightened)[frame]
        elif ghost.state in (GhostState.EATEN, GhostState.ENTERING):
            img, aura = spr.eaten[ghost.facing.index][0], None
        else:
            img = spr.walk[ghost.facing.index][frame]
        self._blit_wrapped(screen, img, aura, cell_center(*ghost.position))

    def _draw_hud(self, screen, game) -> None:
        screen.blit(self.font.render(f"SCORE {game.pacman.score}", False, K.WHITE), (8, 4))
        level_img = self.font.render(f"LV {game.level_index + 1}", False, K.WHITE)
        screen.blit(level_img, level_img.get_rect(topright=(screen.get_width() - 8, 4)))

        y = K.TOP_MARGIN + self.level.height * K.TILE
        life_img = self.sprites.walk[Direction.LEFT.index][1]
        for i in range(game.lives):                       # biểu tượng số mạng
            screen.blit(life_img, (8 + i * 16, y + 2))

        if game.cleared:
            img = self.font.render("CLEARED!", False, K.WHITE)
            screen.blit(img, img.get_rect(midtop=(screen.get_width() // 2 + 20, y + 3)))
