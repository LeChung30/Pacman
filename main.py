import sys

from game.app import run

if __name__ == "__main__":
    # python main.py        -> map 0
    # python main.py 3      -> map 3 (assets/maps/3.json)
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
