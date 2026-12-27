"""Checker for lesson 0008 (G-29, G-30): does every client get cleaned up?

Run from the repo root, on your Mac, no Docker needed:

    uv run python docs/teach/assets/check_client_lifecycle.py

It starts your real AsyncTcpServer in a background thread. Because macOS has
no epoll, it puts `select.poll` behind the epoll API: the masks are the same
(IN=1, OUT=4, ERR=8, HUP=16) and it is level-triggered too. Errno numbers are
macOS ones (reset = 54); on Linux the reset is 104.

Checks, in order:
  1. echo works for two clients at once;
  2. a client that hangs up (FIN) is cleaned up: the loop goes back to idle
     instead of spinning, and the server's socket for it is closed;
  3. a client that resets (RST) doesn't kill the server, and the other client
     is still served;
  4. 20 clients connect and leave: no fds leak.
"""

from __future__ import annotations

import os
import select
import socket
import struct
import sys
import threading
import time
from pathlib import Path

REPO_SRC = Path(os.environ.get("CHECK_SRC", Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(REPO_SRC))

POLLNVAL = getattr(select, "POLLNVAL", 32)


class PollEpoll:
    """select.poll with the select.epoll API. Counts wait calls and events."""

    waits = 0
    nval = 0

    def __init__(self) -> None:
        self._p = select.poll()
        self.closed = False

    def register(self, fd: int, eventmask: int = 0) -> None:
        self._check()
        self._p.register(fd, eventmask)

    def modify(self, fd: int, eventmask: int) -> None:
        self._p.modify(fd, eventmask)

    def unregister(self, fd: int) -> None:
        self._check()
        self._p.unregister(fd)

    def _check(self) -> None:  # real epoll raises this after close()
        if self.closed:
            raise ValueError("I/O operation on closed epoll object")

    def poll(self, timeout: float | None = None, maxevents: int = -1):
        self._check()
        PollEpoll.waits += 1
        ev = self._p.poll(None if timeout is None or timeout < 0 else timeout * 1000)
        # Linux epoll silently drops an fd once it's closed (epoll(7) Q6); poll
        # reports POLLNVAL forever instead. Mimic epoll, but remember it happened.
        for fd, m in ev:
            if m & POLLNVAL:
                PollEpoll.nval += 1
                self._p.unregister(fd)
        return [(fd, m) for fd, m in ev if not m & POLLNVAL]

    def fileno(self) -> int:
        return -1

    def close(self) -> None:
        self.closed = True


if not hasattr(select, "epoll"):
    select.epoll = PollEpoll  # type: ignore[attr-defined]
    for name, val in {"EPOLLIN": 1, "EPOLLOUT": 4, "EPOLLERR": 8, "EPOLLHUP": 16,
                      "EPOLLRDHUP": 0x2000}.items():
        setattr(select, name, val)
else:
    print("This checker is for macOS (it fakes epoll with poll). On Linux, use the Docker checks.")
    sys.exit(2)

from redis_event_loop.server.async_tcp_server import AsyncTcpServer  # noqa: E402

PORT = int(os.environ.get("CHECK_PORT", "4123"))
crash: list[BaseException] = []


def serve() -> None:
    try:
        AsyncTcpServer().start("127.0.0.1", PORT)
    except BaseException as e:  # noqa: BLE001
        crash.append(e)


def open_fds() -> int:
    return len(os.listdir("/dev/fd"))


def waits_per_second() -> int:
    w0 = PollEpoll.waits
    time.sleep(1.0)
    return PollEpoll.waits - w0


def connect() -> socket.socket:
    c = socket.create_connection(("127.0.0.1", PORT), timeout=2)
    time.sleep(0.05)
    return c


def echo_ok(c: socket.socket, msg: bytes) -> bool:
    c.sendall(msg)
    try:
        return c.recv(100) == msg
    except OSError:
        return False


def reset(c: socket.socket) -> None:
    c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    c.close()


def alive() -> str:
    if not crash:
        if not t.is_alive():
            return "  → start() returned without raising: an except around the whole loop ended it."
        return ""
    e = crash[0]
    return f"  → server died: {type(e).__name__}: {e}"


results: list[bool] = []


def report(ok: bool, msg: str, hint: str = "") -> None:
    results.append(ok)
    print(("✓ " if ok else "✗ ") + msg + ("" if ok or not hint else f"\n    {hint}"))


t = threading.Thread(target=serve, daemon=True)
t.start()
time.sleep(0.4)
if crash or not t.is_alive():
    print("✗ server didn't start" + alive())
    sys.exit(1)
base_fds = open_fds()

# 1. echo
a, b = connect(), connect()
report(echo_ok(a, b"PING\r\n") and echo_ok(b, b"hi"), "echo works for two clients at once", alive())

# 2. FIN
fds_with_b = open_fds()
b.close()
time.sleep(0.2)
rate = waits_per_second()
report(
    t.is_alive() and rate < 100,
    f"after a client hangs up, the loop is idle again ({rate} wait() calls/s)",
    "→ the closed client is still registered. Level-triggered: recv() → b'' is reported "
    "on every wait(). (G-29)" if rate >= 100 else alive(),
)
if PollEpoll.nval:
    print("    note: you closed a socket that was still registered. Linux drops it for you"
          " (epoll(7) Q6),\n    but only if no dup of the fd exists. Unregister first, as Redis does.")
    PollEpoll.nval = 0
closed_b = open_fds() <= fds_with_b - 2  # our end of b + the server's end
report(t.is_alive() and closed_b, "the server closed its socket for that client",
       "→ the server-side socket is still open: fd leak. (G-29)")

# 3. RST
c = connect()
reset(c)
time.sleep(0.3)
report(t.is_alive(), "a client reset (RST) doesn't kill the server", alive() + " (G-30)")
if t.is_alive():
    report(echo_ok(a, b"still?"), "the other client is still served after the reset", alive())
else:
    report(False, "the other client is still served after the reset", "→ server is gone. (G-30)")

# 4. leak test
if t.is_alive():
    for i in range(20):
        x = connect()
        x.sendall(b"x")
        reset(x) if i % 2 else x.close()
    time.sleep(0.5)
    a.close()
    time.sleep(0.3)
    leaked = open_fds() - base_fds
    report(t.is_alive() and leaked <= 0, f"20 clients come and go: no leaked fds ({max(leaked, 0)} leaked)",
           (alive() + " (G-30: errors from send belong to this client too)") if crash
           else "→ some client sockets are never closed.")
else:
    report(False, "20 clients come and go: no leaked fds", "→ server is gone. (G-30)")

n = len(results)
print(f"\n{sum(results)} / {n} passed")
sys.exit(0 if all(results) and n == 6 else 1)
