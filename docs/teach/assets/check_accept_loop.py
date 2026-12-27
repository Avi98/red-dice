"""Checker for lesson 0007 (G-21): does the server stay up and accept clients?

Run from the repo root on your Mac, with colima running:

    docker-compose up --build -d
    python3 docs/teach/assets/check_accept_loop.py

It checks behaviour from the outside:
  1. the container is still running and hasn't been restarted (no exit loop);
  2. clients can connect to localhost:3001;
  3. the server really accept()ed them. The kernel completes a TCP handshake
     even if your code never calls accept(), so a successful connect proves
     nothing. Instead we read the listener's accept queue from
     /proc/net/tcp inside the container: it must drain back to 0;
  4. the server is still up afterwards.
"""

from __future__ import annotations

import socket
import subprocess
import sys
import time

PORT = 3001
CLIENTS = 3


def sh(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=False).stdout.strip()


def container_id() -> str:
    return sh("docker-compose", "ps", "-a", "-q").splitlines()[0] if sh("docker-compose", "ps", "-a", "-q") else ""


def state(cid: str) -> tuple[str, int]:
    out = sh("docker", "inspect", "-f", "{{.State.Status}} {{.RestartCount}}", cid)
    status, restarts = out.split()
    return status, int(restarts)


def accept_queue(cid: str) -> int | None:
    """Connections waiting in the listener's accept queue (rx_queue of the LISTEN row)."""
    for line in sh("docker", "exec", cid, "cat", "/proc/net/tcp").splitlines()[1:]:
        f = line.split()
        local, st, queues = f[1], f[3], f[4]
        if local.endswith(f":{PORT:04X}") and st == "0A":  # 0A = LISTEN
            return int(queues.split(":")[1], 16)
    return None


results: list[tuple[bool, str]] = []


def report(ok: bool, msg: str) -> None:
    results.append((ok, msg))
    print(("✓ " if ok else "✗ ") + msg)


cid = container_id()
if not cid:
    print("✗ No container. Run `docker-compose up --build -d` first (and `colima start`).")
    sys.exit(1)

time.sleep(3)
status, restarts0 = state(cid)
report(
    status == "running" and restarts0 == 0,
    f"container stays up (status={status}, restarts={restarts0})"
    + ("" if status == "running" and restarts0 == 0 else
       "  → start() returned and the process exited. Docker keeps restarting it. (G-21)"),
)
if status != "running":
    sys.exit(1)

clients: list[socket.socket] = []
for i in range(CLIENTS):
    try:
        clients.append(socket.create_connection(("127.0.0.1", PORT), timeout=2))
    except OSError as e:
        report(False, f"client {i + 1} connects: {type(e).__name__}: {e}")
        sys.exit(1)
report(True, f"{CLIENTS} clients connect to localhost:{PORT}")

time.sleep(1.5)
q = accept_queue(cid)
if q is None:
    report(False, f"no LISTEN socket on port {PORT} inside the container")
else:
    report(
        q == 0,
        f"server accept()ed every client (accept queue = {q})"
        + ("" if q == 0 else
           "  → connections are queued in the kernel but your loop never accepts them."),
    )

for c in clients:
    c.close()
time.sleep(1)
status, restarts1 = state(cid)
report(
    status == "running" and restarts1 == restarts0,
    f"still running after clients leave (status={status}, restarts={restarts1})",
)

passed = sum(ok for ok, _ in results)
print(f"\n{passed} / 4 passed")
sys.exit(0 if passed == 4 else 1)
