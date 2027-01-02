"""Checker for lesson 0010: would your tests notice if `Epoll` broke?

Run from the repo root (works on macOS, no Docker):

    uv run python docs/teach/assets/check_notifier_tests.py

It runs tests/test_notifier.py once against your real code, which must pass.
Then it runs the same tests again with one `Epoll` method broken at a time.
A good suite goes red every time. Your files are never changed: the breakage is
patched in, in memory, by the small pytest plugin at the bottom of this file.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(os.environ.get("CHECK_ROOT", HERE.parents[3])).resolve()
TESTS = ROOT / "tests" / "test_notifier.py"

# name -> what the broken version does
MUTANTS = {
    "register_wrong_mask": "register() passes mask 0 instead of the one it was given",
    "modify_registers": "modify() calls register() instead",
    "wait_ignores_timeout": "wait() ignores its timeout and blocks forever",
    "unregister_closes_epoll": "unregister() also closes the whole epoll (your G-33)",
}


def run_tests(mutant: str = "") -> tuple[int, str]:
    path = [str(ROOT / "src"), str(HERE.parent), os.environ.get("PYTHONPATH", "")]
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(p for p in path if p),
        "PYTHONDONTWRITEBYTECODE": "1",
        "BREAK_EPOLL": mutant,
    }
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider"]
    cmd += ["-p", HERE.stem, str(TESTS)]
    done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def stop(message: str, hint: str, output: str = "") -> None:
    print(f"✗ {message}\n    → {hint}")
    if output:
        print("\n" + "\n".join("    | " + line for line in output.splitlines()[-25:]))
    print(f"\n0 / {len(MUTANTS) + 1} passed")
    sys.exit(1)


def main() -> None:
    if not TESTS.exists():
        stop("tests/test_notifier.py doesn't exist", "lesson 0010, section 5, step 2")

    code, out = run_tests()
    if code == 5:
        stop("pytest found no tests", "test functions must be named test_…")
    if "'select' has no attribute 'epoll'" in out:
        if "notifier.py" in out and ("-> select.epoll" in out):
            stop(
                "notifier.py can't be imported on this machine",
                "lesson 0010, section 1: the annotation runs at import time (G-45)",
            )
        stop(
            "select.epoll doesn't exist here, so it can't be replaced or called",
            "does every test use the fixture, and does setattr have raising=False?",
            out,
        )
    if code != 0:
        stop("your tests fail on your own code", "fix this before going on", out)
    print("✓ your tests pass on your code")

    passed = 1
    for name, what in MUTANTS.items():
        code, out = run_tests(name)
        caught = code == 1  # 1 = tests ran and failed; anything else isn't a catch
        passed += caught
        print(f"{'✓ caught' if caught else '✗ missed'}: {what}")
        if code not in (0, 1):
            print(f"    pytest stopped with exit code {code}:\n{out[-800:]}")

    print(f"\n{passed} / {len(MUTANTS) + 1} passed")
    sys.exit(0 if passed == len(MUTANTS) + 1 else 1)


# --- the pytest plugin: loaded in the child process with `-p` ----------------


def pytest_configure() -> None:
    mutant = os.environ.get("BREAK_EPOLL")
    if not mutant:
        return

    from redis_event_loop.core.notifier import Epoll

    register, wait, unregister = Epoll.register, Epoll.wait, Epoll.unregister

    def unregister_and_close(self: Epoll, fd: int) -> None:
        unregister(self, fd)
        self.notify.close()

    broken = {
        "register_wrong_mask": (
            "register",
            lambda self, fd, mask: register(self, fd, 0),
        ),
        "modify_registers": ("modify", lambda self, fd, mask: register(self, fd, mask)),
        "wait_ignores_timeout": ("wait", lambda self, timeout: wait(self, -1)),
        "unregister_closes_epoll": ("unregister", unregister_and_close),
    }
    setattr(Epoll, *broken[mutant])


if __name__ == "__main__":
    main()
