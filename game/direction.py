from enum import Enum


class Direction(Enum):
    # Thứ tự RIGHT, DOWN, LEFT, UP trùng với: bit trong collision_map và hàng trong sprite sheet.
    RIGHT = (1, 0)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    UP = (0, -1)

    @property
    def dx(self) -> int:
        return self.value[0]

    @property
    def dy(self) -> int:
        return self.value[1]

    @property
    def index(self) -> int:
        return _ORDER.index(self)

    def opposite(self) -> "Direction":
        return _OPPOSITE[self]


_ORDER = list(Direction)
_OPPOSITE = {
    Direction.RIGHT: Direction.LEFT,
    Direction.LEFT: Direction.RIGHT,
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
}
