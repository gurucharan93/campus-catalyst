"""Entry point:  python main.py"""
import sys
from campus_catalyst.cli import run

if __name__ == "__main__":
    try:
        run()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
        sys.exit(0)
