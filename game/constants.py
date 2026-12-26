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

# ---- Luật chơi ----
START_LIVES = 3
FRIGHT_TIME = 6.0          # giây ma sợ sau khi ăn energizer
FRIGHT_FLASH_TIME = 2.0    # giây cuối nhấp nháy báo sắp hết sợ
FRIGHT_FLASH_STEP = 0.25
GHOST_FRIGHT_SPEED = 4.5   # ma đang sợ chạy chậm
GHOST_EATEN_SPEED = 14.0   # mắt ma chạy về nhà rất nhanh
REVIVE_DELAY = 1.0         # giây ở trong nhà trước khi ma hồi sinh đi ra lại
DEATH_DELAY = 2.5          # giây từ lúc Pacman chết tới khi hồi sinh/game over
CLEAR_DELAY = 2.0          # giây dừng lại sau khi ăn hết chấm rồi mới qua màn
GHOST_EAT_SCORE = 200      # ma thứ 1 = 200, thứ 2 = 400, 800, 1600 (tối đa)


# ---- Menu / lưu trữ ----
SAVE_VERSION = 1
AUTOSAVE_INTERVAL = 1.0      # giây giữa 2 lần tự lưu ván đang chơi
MAX_HIGHSCORES = 10
YELLOW = (255, 221, 0)

DIFFICULTIES = {
    # ghost_speed: nhân tốc độ ma | random_bonus: cộng vào xác suất đi bừa | fright_time: số giây ma sợ
    "easy":   {"ghost_speed": 0.85, "random_bonus": 0.15,  "fright_time": 8.0},
    "normal": {"ghost_speed": 1.0,  "random_bonus": 0.0,   "fright_time": FRIGHT_TIME},
    "hard":   {"ghost_speed": 1.0,  "random_bonus": -0.10, "fright_time": 4.0},
}