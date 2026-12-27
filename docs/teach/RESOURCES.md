# Redis Event Loop Resources

## Knowledge

- [Python docs: `select`, epoll objects](https://docs.python.org/3/library/select.html#edge-and-level-trigger-polling-epoll-objects)
  The API you call directly. Use for: `register` / `modify` / `unregister`, `poll()` return shape and timeout units, `.closed`.
- [Redis source: `src/ae_epoll.c`](https://github.com/redis/redis/blob/unstable/src/ae_epoll.c)
  Redis's real epoll backend, ~140 lines of C. Use for: comparing your notifier with `aeApiAddEvent` / `aeApiPoll`.
- [redis.io: Event library internals](https://redis.io/docs/latest/operate/oss_and_stack/reference/internals/internals-rediseventlib/)
  Prose walkthrough of `ae`. Use for: the big picture before reading the C.
- [man7: `epoll_ctl(2)`](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html)
  The syscall behind `epoll.register`. Use for: what ADD/MOD/DEL and EPOLLIN really mean.
- [Python docs: `py_compile`](https://docs.python.org/3/library/py_compile.html)
  Compile-check a file without running it. Use for: catching syntax errors before committing.
- [Python docs: Descriptor HowTo Guide](https://docs.python.org/3/howto/descriptor.html)
  Raymond Hettinger's guide, with a pure-Python `object.__getattribute__`. Use for: data vs non-data descriptors, attribute lookup order, `property`/`__set_name__`.
- [Python reference: Invoking Descriptors](https://docs.python.org/3/reference/datamodel.html#invoking-descriptors)
  The formal language rule. Use for: exact precedence wording.

- [Redis latency guide: "Latency induced by swapping"](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
  Official Redis docs. Use for: why a swapped page stops the Redis process, the `smaps` "Swap:" check, the vmstat si/so rule. Lesson 0005's primary source.
- [Brendan Gregg: Linux Load Averages: Solving the Mystery](https://www.brendangregg.com/blog/2017-08-08/linux-load-averages.html)
  Use for: Linux load counts D-state (uninterruptible) tasks; other OSes count CPU only.
- [man7: `vmstat(8)`](https://man7.org/linux/man-pages/man8/vmstat.8.html) and [`ps(1)`](https://man7.org/linux/man-pages/man1/ps.1.html)
  Use for: si/so/b/wa column meanings; D/R/S state codes. macOS `U` state: `man ps` locally (FreeBSD's page doesn't list U).

- [Python Socket Programming HOWTO](https://docs.python.org/3/howto/sockets.html#using-a-socket)
  Short, official. Use for: "recv returns 0 bytes = peer closed", disconnecting, when sockets die. Lesson 0008's primary source.
- [man7: `epoll(7)`](https://man7.org/linux/man-pages/man7/epoll.7.html)
  Use for: the Q&A section (Q6: closing an fd vs removing it from the interest list; level- vs edge-triggered).
- [Redis source: `src/networking.c`](https://github.com/redis/redis/blob/unstable/src/networking.c) and [`src/socket.c`](https://github.com/redis/redis/blob/unstable/src/socket.c)
  Use for: `readQueryFromClient` (nread 0 / -1 → `freeClientAsync`), `connSocketClose` (delete event, then close), `connSocketAcceptHandler`.

## Wisdom (Communities)

- [Redis community hub](https://redis.io/community/): the official forums and Discord. Use for: internals and ops questions.
- [r/redis](https://www.reddit.com/r/redis/): practitioner questions about Redis in production.

## Gaps
- None open.
