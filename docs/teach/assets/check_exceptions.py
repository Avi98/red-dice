"""Checker for lesson 0012: your own exceptions, caught in the right place.

Run from the repo root (pure Python, no Docker):

    uv run python docs/teach/assets/check_exceptions.py

Contract:
  src/redis_event_loop/core/errors.py
    Incomplete, RespError      plain exceptions
    ProtocolError(reason, pos) message has the reason and the position; .pos too
  micro_lesson/next_step.py
    next_step(decode, data)    calls decode(data) and returns
      "run"    it returned normally
      "wait"   it raised Incomplete
      "close"  it raised ProtocolError
      any other exception is a bug and must come out unchanged
"""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, NoReturn

ROOT = Path(os.environ.get("CHECK_ROOT", Path(__file__).resolve().parents[3]))
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
TOTAL = 8


def load(name: str, path: str) -> Any:  # noqa: ANN401
    if not (ROOT / path).exists():
        return None
    try:
        return importlib.import_module(name)
    except Exception as e:  # noqa: BLE001
        print(f"✗ {path} can't be imported: {type(e).__name__}: {e}")
        print(f"\n0 / {TOTAL} passed")
        sys.exit(1)


errors = load("redis_event_loop.core.errors", "src/redis_event_loop/core/errors.py")
step = load("micro_lesson.next_step", "micro_lesson/next_step.py")


def get(module: Any, name: str, path: str) -> Any:  # noqa: ANN401
    assert module is not None, f"{path} doesn't exist yet"
    assert hasattr(module, name), f"{path} doesn't define {name}"
    return getattr(module, name)


def error(name: str) -> type[Exception]:
    return get(errors, name, "core/errors.py")


def protocol_error() -> Exception:
    try:
        return error("ProtocolError")("bad length", 4)
    except TypeError as e:
        raise AssertionError(f"ProtocolError('bad length', 4) failed: {e}") from e


def raiser(exc: BaseException) -> Callable[[bytes], NoReturn]:
    def decode(data: bytes) -> NoReturn:
        raise exc

    return decode


def outcome(decode: Callable[[bytes], Any], want: str) -> None:
    next_step = get(step, "next_step", "micro_lesson/next_step.py")
    try:
        got = next_step(decode, b"data")
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"raised {type(e).__name__}, want {want!r}") from e
    assert got == want, f"returned {got!r}, want {want!r}"


def three_exceptions_exist() -> None:
    for name in ("Incomplete", "ProtocolError", "RespError"):
        cls = error(name)
        assert isinstance(cls, type) and issubclass(cls, Exception), (
            f"{name} must inherit from Exception"
        )


def catching_one_does_not_catch_another() -> None:
    names = ("Incomplete", "ProtocolError", "RespError")
    for a in names:
        for b in names:
            assert a == b or not issubclass(error(a), error(b)), (
                f"`except {b}` would also catch {a}"
            )


def messages_survive() -> None:
    text = str(error("RespError")("ERR unknown command"))
    assert text == "ERR unknown command", f"str(RespError(...)) is {text!r}"
    text = str(protocol_error())
    assert "bad length" in text and "4" in text, (
        f"str(ProtocolError('bad length', 4)) is {text!r}"
    )
    assert not text.startswith("("), (
        f"str() is {text!r}: no message was passed to super().__init__"
    )


def protocol_error_knows_its_position() -> None:
    e = protocol_error()
    assert getattr(e, "pos", None) == 4, (
        f"e.pos is {getattr(e, 'pos', 'not there')!r}, want 4"
    )


def a_whole_frame_runs() -> None:
    outcome(lambda data: ([b"PING"], 14), "run")
    outcome(lambda data: (None, 5), "run")  # null is a value, not a failure


def incomplete_waits() -> None:
    outcome(raiser(error("Incomplete")()), "wait")


def protocol_error_closes() -> None:
    outcome(raiser(protocol_error()), "close")


def bugs_are_not_hidden() -> None:
    next_step = get(step, "next_step", "micro_lesson/next_step.py")
    for bug in (TypeError("bug"), KeyError("bug"), KeyboardInterrupt()):
        name = type(bug).__name__
        try:
            got = next_step(raiser(bug), b"data")
        except BaseException as e:  # noqa: BLE001
            assert e is bug, f"{name} came out as {type(e).__name__}"
            continue
        raise AssertionError(f"{name} was swallowed: you returned {got!r}")


CHECKS: list[Callable[[], None]] = [
    three_exceptions_exist,
    catching_one_does_not_catch_another,
    messages_survive,
    protocol_error_knows_its_position,
    a_whole_frame_runs,
    incomplete_waits,
    protocol_error_closes,
    bugs_are_not_hidden,
]

passed = 0
for check in CHECKS:
    hint = ""
    try:
        check()
    except AssertionError as e:
        hint = str(e)
    except Exception as e:  # noqa: BLE001
        hint = f"{type(e).__name__}: {e}"
    passed += not hint
    print(("✗ " if hint else "✓ ") + check.__name__.replace("_", " "))
    if hint:
        print(f"    {hint}")

print(f"\n{passed} / {TOTAL} passed")
sys.exit(0 if passed == TOTAL else 1)
