"""Checker for lesson 0006: is Notifier.poll a well-behaved EpollDescriptor?

Run from the repo root (works on macOS, no Docker needed):

    uv run python docs/teach/assets/check_epoll_descriptor.py

On macOS `select.epoll` doesn't exist, so this script patches in a tiny fake
before importing your real notifier.py. On Linux it uses the real epoll.
It checks behaviour, not names: whatever you call your descriptor class, it
only has to behave as lesson 0006 describes.
"""

from __future__ import annotations

import inspect
import select
import socket  # import before patching select: socket/selectors probe it
import sys
import traceback
from pathlib import Path

import os

REPO_SRC = Path(os.environ.get("CHECK_SRC", Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(REPO_SRC))

FAKE = not hasattr(select, "epoll")
if FAKE:

    class _FakeEpoll:
        """Just enough of select.epoll for the descriptor checks."""

        _next_fd = 100

        def __init__(self) -> None:
            _FakeEpoll._next_fd += 1
            self._fd = _FakeEpoll._next_fd
            self.closed = False
            self.registered: dict[int, int] = {}

        def fileno(self) -> int:
            return self._fd

        def close(self) -> None:
            self.closed = True

        def register(self, fd: int, eventmask: int = 0) -> None:
            self.registered[fd] = eventmask

        def poll(self, timeout: float | None = None, maxevents: int = -1):
            return []

    select.epoll = _FakeEpoll  # type: ignore[attr-defined]
    select.EPOLLIN = 1  # type: ignore[attr-defined]

results: list[tuple[bool, str, str]] = []


def check(name: str, fn) -> None:
    try:
        fn()
        results.append((True, name, ""))
    except AssertionError as e:
        results.append((False, name, str(e)))
    except Exception as e:  # noqa: BLE001
        results.append((False, name, f"{type(e).__name__}: {e}"))


try:
    from redis_event_loop.core import notifier as mod
except Exception:  # noqa: BLE001
    print("✗ notifier.py failed to import:\n")
    traceback.print_exc(limit=2)
    print(
        "\nHint: if it says `unsupported operand type(s) for |`, a class"
        " attribute is shadowing a module-level name used in an annotation."
        " (lesson 0006, trap 1)"
    )
    sys.exit(1)

Notifier = mod.Notifier
Epoll = select.epoll  # type: ignore[attr-defined]


def is_data_descriptor() -> None:
    attr = inspect.getattr_static(Notifier, "poll", None)
    assert attr is not None, (
        "Notifier has no class attribute `poll`. Put `poll = EpollDescriptor()`"
        " in the class body of NotifierAbc."
    )
    t = type(attr)
    assert hasattr(t, "__get__"), f"Notifier.poll is a plain {t.__name__}, not a descriptor."
    assert hasattr(t, "__set__") or hasattr(t, "__delete__"), (
        f"{t.__name__} has __get__ but no __set__, so it's a non-data descriptor:"
        " self.poll = ... would just write to __dict__ and hide it."
    )
    assert not isinstance(attr, property), (
        "That's a @property. Lesson 0006 asks for your own descriptor class."
    )


def class_access_returns_descriptor() -> None:
    attr = inspect.getattr_static(Notifier, "poll")
    got = Notifier.poll
    assert got is attr, (
        f"Notifier.poll (class access) returned {got!r}. When instance is None,"
        " __get__ should return the descriptor itself."
    )


def construct_and_read_none() -> None:
    n = Notifier()
    got = n.poll
    assert got is None, f"A fresh Notifier().poll should be None, got {got!r}."


def init_stores_epoll() -> None:
    n = Notifier()
    n.init()
    assert isinstance(n.poll, Epoll), f"After init(), poll should be an epoll, got {n.poll!r}."
    assert n.notifier is n.poll, "The notifier property should return the same object."
    n.poll.close()


def stored_under_private_key() -> None:
    n = Notifier()
    n.init()
    assert "poll" not in vars(n), (
        "vars(n) has a 'poll' key. Store under a different name (e.g. '_poll');"
        " see __set_name__."
    )
    assert any(v is n.poll for v in vars(n).values()), (
        "The epoll isn't in the instance's __dict__. Is it stored on the"
        " descriptor instead? (trap 3)"
    )
    n.poll.close()


def two_instances_isolated() -> None:
    a, b = Notifier(), Notifier()
    a.init()
    assert b.poll is None, (
        "Initialising one Notifier changed another one's poll. The value is"
        " stored on the descriptor, which every instance shares. (trap 3)"
    )
    b.init()
    assert a.poll is not b.poll, "Two Notifiers share one epoll object."
    a.poll.close()
    b.poll.close()


def rejects_wrong_type() -> None:
    n = Notifier()
    try:
        n.poll = 42  # type: ignore[assignment]
    except TypeError:
        return
    raise AssertionError("n.poll = 42 should raise TypeError.")


def refuses_to_replace_live_epoll() -> None:
    n = Notifier()
    n.init()
    first = n.poll
    try:
        n.poll = Epoll()
    except (RuntimeError, ValueError):
        assert n.poll is first, "It raised, but still replaced the old epoll."
        first.close()
        return
    raise AssertionError(
        "Replacing a live epoll was allowed. Every registration on the old one"
        " is lost and its fd leaks. Raise RuntimeError instead."
    )


def can_replace_after_close() -> None:
    n = Notifier()
    n.init()
    n.poll.close()
    fresh = Epoll()
    n.poll = fresh  # a closed epoll may be replaced
    assert n.poll is fresh, "After the old epoll is closed, assigning a new one should work."
    fresh.close()


def register_still_works() -> None:
    s = socket.socket()
    try:
        n = Notifier()
        n.init()
        n.register(s)
        n.get_events()
        n.poll.close()
    finally:
        s.close()


for fn in [
    is_data_descriptor,
    class_access_returns_descriptor,
    construct_and_read_none,
    two_instances_isolated,
    init_stores_epoll,
    stored_under_private_key,
    rejects_wrong_type,
    refuses_to_replace_live_epoll,
    can_replace_after_close,
    register_still_works,
]:
    check(fn.__name__.replace("_", " "), fn)
    if fn is is_data_descriptor and not results[-1][0]:
        break  # nothing else is meaningful yet

backend = "fake epoll (macOS)" if FAKE else "real select.epoll (Linux)"
print(f"Lesson 0006 checker · backend: {backend}\n")
for ok, name, msg in results:
    print(f"{'✓' if ok else '✗'} {name}")
    if msg:
        print(f"    {msg}")
passed = sum(ok for ok, _, _ in results)
print(f"\n{passed} / {len(results)} passed")
sys.exit(0 if passed == len(results) and len(results) == 10 else 1)
