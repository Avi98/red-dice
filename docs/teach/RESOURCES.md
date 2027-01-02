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

- [Redis serialization protocol specification](https://redis.io/docs/latest/develop/reference/protocol-spec/)
  The official RESP2/RESP3 spec. Use for: type bytes, nulls, inline commands, pipelining. Lesson 0009's primary source.
- [Redis 7.2 source: `processMultibulkBuffer`](https://github.com/redis/redis/blob/7.2/src/networking.c) and [redis-py `_parsers/resp2.py`](https://github.com/redis/redis-py/blob/master/redis/_parsers/resp2.py)
  Use for: the two ways to handle incomplete input (save state and resume vs rewind and retry).
- [Python docs: bytes objects](https://docs.python.org/3/library/stdtypes.html#bytes-objects)
  Use for: indexing vs slicing, `find`, `decode`. Lesson 0009, section 0.
- [Sans-I/O](https://sans-io.readthedocs.io/)
  Use for: why protocol parsers shouldn't touch sockets.

- [pytest: How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
  Official. Use for: requesting fixtures, scopes, `yield` teardown. Lesson 0010's primary source.
- [pytest: monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)
  Use for: `setattr(..., raising=False)`, environment variables, automatic undo.
- [pytest: Good Integration Practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html) and [Configuration](https://docs.pytest.org/en/stable/reference/customize.html)
  Use for: test discovery, `src` layout, import modes, `testpaths`.
- [Python docs: `unittest.mock`](https://docs.python.org/3/library/unittest.mock.html)
  Use for: `spec`, `return_value`, `side_effect`, "Where to patch", and why mocks still need integration tests.

- [Python tutorial: Dictionaries](https://docs.python.org/3/tutorial/datastructures.html#dictionaries)
  Official, short. Lesson 0011's primary source.
- [Python docs: mapping types](https://docs.python.org/3/library/stdtypes.html#typesmapping) and [glossary: hashable](https://docs.python.org/3/glossary.html#term-hashable)
  Use for: exact behaviour of each dict method, insertion order, which objects can be keys.

- [Python tutorial: Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html)
  Official. Use for: handling, raising, chaining, user-defined exceptions. Lesson 0012's primary source.
- [Python docs: built-in exceptions](https://docs.python.org/3/library/exceptions.html#exception-hierarchy)
  Use for: the class tree, i.e. what an `except` line really catches.

## Wisdom (Communities)

- [Redis community hub](https://redis.io/community/): the official forums and Discord. Use for: internals and ops questions.
- [r/redis](https://www.reddit.com/r/redis/): practitioner questions about Redis in production.

## Gaps
- None open.
