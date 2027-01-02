"""Checker for lesson 0011: a tiny Redis keyspace on top of a dict.

Run from the repo root (pure Python, no Docker):

    uv run python docs/teach/assets/check_mini_store.py

Contract: micro_lesson/mini_store.py defines execute(store, args)
  store  the dict that holds the data; execute changes it
  args   a command as the RESP decoder gives it, e.g. [b"SET", b"k", b"v"]
  SET k v      -> "OK"
  GET k        -> the value, or None
  EXISTS k     -> 1 or 0
  DEL k [k …]  -> how many keys were really removed
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(os.environ.get("CHECK_ROOT", Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(ROOT))
TOTAL = 7


def stop(message: str) -> None:
    print(f"✗ {message}\n\n0 / {TOTAL} passed")
    sys.exit(1)


if not (ROOT / "micro_lesson" / "mini_store.py").exists():
    stop("micro_lesson/mini_store.py doesn't exist yet: lesson 0011, section 5")
try:
    from micro_lesson import mini_store
except Exception as e:  # noqa: BLE001
    stop(f"mini_store.py can't be imported: {type(e).__name__}: {e}")
if not hasattr(mini_store, "execute"):
    stop("mini_store.py doesn't define execute(store, args)")


def expect(store: dict[bytes, bytes], args: list[bytes], want: object) -> None:
    before = dict(store)
    try:
        got: Any = mini_store.execute(store, args)
    except Exception as e:  # noqa: BLE001
        raise AssertionError(
            f"{args} on {before} raised {type(e).__name__}: {e}"
        ) from e
    assert type(got) is type(want) and got == want, (
        f"{args} on {before} returned {got!r}, want {want!r}"
    )


def holds(store: dict[bytes, bytes], want: dict[bytes, bytes]) -> None:
    assert store == want, f"the store is now {store}, want {want}"


def set_stores_and_replaces() -> None:
    store: dict[bytes, bytes] = {}
    expect(store, [b"SET", b"k", b"1"], "OK")
    holds(store, {b"k": b"1"})
    expect(store, [b"SET", b"k", b"2"], "OK")
    holds(store, {b"k": b"2"})


def get_returns_the_value() -> None:
    expect({b"k": b"v"}, [b"GET", b"k"], b"v")
    expect({b"k": b""}, [b"GET", b"k"], b"")


def get_missing_is_none_and_adds_nothing() -> None:
    store = {b"k": b"v"}
    expect(store, [b"GET", b"nope"], None)
    holds(store, {b"k": b"v"})


def exists_looks_at_keys() -> None:
    expect({b"k": b"v"}, [b"EXISTS", b"k"], 1)
    expect({b"k": b"v"}, [b"EXISTS", b"v"], 0)


def an_empty_value_still_exists() -> None:
    expect({b"k": b""}, [b"EXISTS", b"k"], 1)
    store = {b"k": b""}
    expect(store, [b"DEL", b"k"], 1)
    holds(store, {})


def del_removes_one_key() -> None:
    store = {b"a": b"1", b"b": b"2"}
    expect(store, [b"DEL", b"a"], 1)
    holds(store, {b"b": b"2"})
    expect(store, [b"DEL", b"a"], 0)


def del_counts_only_real_removals() -> None:
    store = {b"a": b"1", b"b": b"2", b"c": b"3"}
    expect(store, [b"DEL", b"a", b"nope", b"b", b"a"], 2)
    holds(store, {b"c": b"3"})


CHECKS: list[Callable[[], None]] = [
    set_stores_and_replaces,
    get_returns_the_value,
    get_missing_is_none_and_adds_nothing,
    exists_looks_at_keys,
    an_empty_value_still_exists,
    del_removes_one_key,
    del_counts_only_real_removals,
]

passed = 0
for check in CHECKS:
    hint = ""
    try:
        check()
    except AssertionError as e:
        hint = str(e)
    passed += not hint
    print(("✗ " if hint else "✓ ") + check.__name__.replace("_", " "))
    if hint:
        print(f"    {hint}")

print(f"\n{passed} / {TOTAL} passed")
sys.exit(0 if passed == TOTAL else 1)
