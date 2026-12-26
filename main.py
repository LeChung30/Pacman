import sys

from scenes.manager import run

if __name__ == "__main__":
    # python main.py      -> mở menu
    # python main.py 3    -> vào thẳng map 3 (tiện khi đang viết code)
    run(sys.argv[1] if len(sys.argv) > 1 else None)