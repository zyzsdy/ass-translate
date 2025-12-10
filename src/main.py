import sys
import os

# Add the src directory to sys.path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tui.app import run

def main():
    run()


if __name__ == "__main__":
    main()
