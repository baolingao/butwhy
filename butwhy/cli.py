"""
CLI entry point — `butwhy` command line tool.

    butwhy                    # show version + Zen of Why
    butwhy --version          # version only
    butwhy --explain file.py  # run a script and explain any errors
    butwhy --clear-cache      # clear explanation cache
"""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(
        prog="butwhy",
        description="Stop guessing. Start understanding. Your Python errors, explained.",
    )
    parser.add_argument(
        "-V", "--version",
        action="store_true",
        help="Print version and exit",
    )
    parser.add_argument(
        "--explain",
        metavar="FILE",
        help="Run a Python file and explain any errors that occur",
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Clear the explanation cache",
    )
    parser.add_argument(
        "--language",
        choices=["en", "zh"],
        default=None,
        help="Set explanation language (en or zh)",
    )

    args = parser.parse_args()

    if args.version:
        from butwhy import __version__
        print(f"butwhy {__version__}")
        return 0

    if args.clear_cache:
        from butwhy.cache import clear_cache
        import tempfile
        import os
        cache_dir = os.path.join(tempfile.gettempdir(), "butwhy_cache")
        count = clear_cache(cache_dir)
        print(f"Cleared {count} cached explanation(s).")
        return 0

    if args.language:
        import os
        os.environ["BUTWHY_LANGUAGE"] = args.language

    if args.explain:
        script = args.explain
        code = f"import butwhy; exec(open('{script}', encoding='utf-8').read())"
        try:
            exec(compile(code, script, "exec"), {"__name__": "__main__"})
        except SystemExit:
            pass
        except BaseException:
            pass
        return 0

    # Default: show version + Zen
    from butwhy import __version__, this
    print(f"butwhy {__version__}")
    print()
    print(this)
    print()
    print("Usage:")
    print("  import butwhy              # enable error explanations")
    print("  butwhy --explain file.py   # run a file with explanations")
    print("  butwhy --clear-cache       # clear cached explanations")
    print()
    print("Set OPENAI_API_KEY for AI-powered deep explanations.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
