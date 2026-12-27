# Built the wait loop; next gap is the client lifecycle

On 2026-12-28 the user wrote the G-21 loop themselves after lesson 0007: a `wait()` method on the `Epoll` wrapper (timeout in seconds), `while True` → `for fd, event in ...` → accept on the listener fd → register the client. They also fixed G-26 and G-27 (private `_notify` storage behind a read-only property) without step-by-step help, so lessons 0004/0006 on descriptors have landed in code.

They went beyond the brief and started an echo server. That exposed what they *haven't* got yet, all about client sockets: hang-up (`recv` → `b''`) causes a level-triggered spin (G-29), an unhandled `ConnectionResetError` kills every client (G-30), `and` vs `&` on masks (G-31), and `sendall` on a non-blocking socket (G-32).

**Implications:** The next lesson's zone is the client lifecycle: read → EOF/reset → unregister → close, and "no per-client error escapes the loop". Output buffers + `EPOLLOUT` (G-32) come after that. The bitmask `&` point from lesson 0003 didn't stick, so revisit it with retrieval practice. See [[0001-mission-narrowed-to-linux-epoll]].
