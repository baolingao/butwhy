"""
Support `python -m butwhy` — prints version and Zen of Why.

    python -m butwhy          # prints version + this
    python -m butwhy --version
"""

import sys


def main():
    from . import __version__, this

    if "--version" in sys.argv or "-V" in sys.argv:
        print(f"butwhy {__version__}")
        return

    print(f"butwhy {__version__}")
    print()
    print(this)
    print()
    print("Usage: import butwhy  —  your errors will be explained.")
    print("       set OPENAI_API_KEY=sk-... for AI-powered explanations.")


if __name__ == "__main__":
    main()
