TILE = 8                 # 1 ô = 8px (độ phân giải gốc của asset); cửa sổ tự phóng to bằng pygame.SCALED
FPS = 60
TOP_MARGIN = 20          # vùng HUD phía trên map (điểm số)
BOTTOM_MARGIN = 17       # vùng phía dưới map (mạng, trái cây - làm sau)

PACMAN_SPEED = 7.5       # ô / giây (= 1px mỗi frame ở 60 FPS như bản gốc)
WALK_FRAME_TIME = 0.125  # giây / khung hình animation
ENERGIZER_BLINK = 0.25   # giây

DEFAULT_SKIN = "default"

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# ---- Ma ----
GHOST_SPEED = 7.0         # ô / giây (hơi chậm hơn Pacman để còn chơi được)
GHOST_SLOW_FACTOR = 0.5   # nhân tốc độ khi ở slow_zone (đường hầm)
GHOST_LEAVE_SPEED = 4.0   # tốc độ đi ra khỏi nhà ma
GHOST_FRAME_TIME = 0.125
COLLISION_DIST = 0.75     # khoảng cách (đơn vị ô) coi là va chạm

# tên: (giây chờ trước khi ra khỏi nhà, xác suất đi ngẫu nhiên ở mỗi ngã rẽ)
# xác suất ngẫu nhiên là "núm vặn độ khó": 0 = đuổi hoàn hảo
GHOSTS = {
    "blinky": (0.0, 0.0),
    "pinky": (2.0, 0.10),
    "inky": (5.0, 0.20),
    "clyde": (8.0, 0.30),
}
