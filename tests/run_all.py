"""Runs every offline test of DTM's part of Courseplay (tests/test_*.py). No game needed.

    pip install lupa
    python tests/run_all.py            exit code 0 = all passed (-v: the Lua tracebacks of failures)

Each test loads the mod's real scripts into Lua 5.1 (lupa) on a stand-in for the game (tests/harness.py,
tests/lua/) or reads the shipped XML, and checks numbered requirements of docs/specs; the check messages name their
IDs.
"""
import importlib
import pathlib
import sys
import traceback

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # no __pycache__ in the repo

import harness  # noqa: E402


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    for path in sorted(HERE.glob("test_*.py")):
        if not only or any(o in path.stem for o in only):
            importlib.import_module(path.stem)
    failed = 0
    for fn in harness.TESTS:
        try:
            fn()
            print(f"ok    {fn.__module__}.{fn.__name__}")
        except Exception as e:  # a Lua error in the mod is a failed test too
            failed += 1
            print(f"FAIL  {fn.__module__}.{fn.__name__}: {str(e).splitlines()[0] if str(e) else e!r}")
            if "-v" in sys.argv:
                traceback.print_exc()
    print(f"\n{len(harness.TESTS) - failed} of {len(harness.TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
