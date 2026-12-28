# Pacman Py

Pacman Py la mot tro choi Pacman 2D duoc viet bang Python va Pygame.
Du an co nhieu ban do, nhieu skin Pacman/ma, che do man hinh, 3 muc do kho,
AI di duong bang BFS va he thong luu/tiep tuc van choi.

## Tinh nang

- Dieu khien Pacman bang phim mui ten hoac WASD
- 10 ban do duoc nap tu cac file JSON trong `assets/maps`
- Ma co hanh vi lai bang duong ngan nhat va hanh vi ngau nhien
- Cac che do de, thuong va kho
- Skin Pacman va giao dien
- Tu dong luu van choi dang choi va diem cao
- Ho tro toan man hinh bang phim F11
- Bo test tu dong cho logic map, Pacman, ma va render headless

## Yeu cau

- Python 3.10 tro len
- Pygame 2.6 tro len
- pytest de chay test

## Cai dat

Tai source code, mo terminal tai thu muc du an va cai cac thu vien:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Co the tao moi truong ao de tranh gay xung dot thu vien:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Neu Windows chan cach kich hoat policy cua PowerShell, dung Command Prompt:

```bat
.venv\Scripts\activate.bat
```

## Chay game

Mo menu chinh:

```powershell
python main.py
```

Vao thang mot map cu the (vi du map 3):

```powershell
python main.py 3
```

## Dieu khien

| Phim | Chuc nang |
|---|---|
| W / mui ten len | Di len |
| S / mui ten xuong | Di xuong |
| A / mui ten trai | Sang trai |
| D / mui ten phai | Sang phai |
| F11 | Bat/tat toan man hinh |
| ESC | Tiep tuc/man hinh |

## Chay test

Chay toan bo test:

```powershell
python -m pytest
```

Chay mot nhom test cu the:

```powershell
python -m pytest tests/test_core.py
python -m pytest tests/test_ghosts.py
```

## Cau truc du an

```text
Pacman/
|-- main.py                # Diem bat dau cua ung dung
|-- ai/                    # BFS, tim duong va chien luoc ma
|-- assets/
|   |-- images/            # Hinh Pacman, ma, map va bieu tuong
|   |-- maps/              # Du lieu cac ban do JSON
|   |-- fonts/             # Font chu
|   `-- sounds/            # Am thanh
|-- game/                  # Logic, entity, map, render va luu tru
|-- scenes/                # Menu, scene choi va quan ly scene
`-- tests/                 # Test logic va render headless
```

## Luu va cau hinh

Game tu dong luu tien trinh va diem cao bang JSON trong thu muc cau hinh
nguoi dung cua he dieu hanh. Vi du tren Windows, du lieu co the duoc luu tai:

```text
%APPDATA%\PacmanPy\
```

## Ghi chu phat trien

- Khong can cai them package ngoai Pygame va pytest.
- Cac asset nam trong thu muc `assets`, khong nen doi vi tri khi chay project.
- Khi them map moi, dat file JSON vao `assets/maps` va dam bao map co diem
  xuat phat Pacman hop le.
