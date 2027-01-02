# Gaps & Mistakes Log

A running log of bugs found in reviews and the mental-model gaps behind them.
Fix them yourself. Tick the box and add a one-line note on what you learned.

Legend: **Bug** = what's wrong · **Gap** = the concept behind it · **Hint** = where to look

---

## Review 1 — 2026-12-12 — commit `ec4e939` "notifier event loop" (Lesson 2)

### Blockers (server cannot run)

- [ ] **G-01 · Unfinished line → SyntaxError**
  - **Where:** `src/redis_event_loop/core/notifier.py:55` (`self.`)
  - **Bug:** The package fails to import, so `main()` never runs.
  - **Gap:** Habit: run it (or at least `python -c "import redis_event_loop.core.notifier"`) before committing.
  - **Hint:** Finish the epoll branch of `register()`. Lesson 2 §2.1 shows the call.

- [ ] **G-02 · Listener never registered with the notifier**
  - **Where:** `src/redis_event_loop/server/async_tcp_server.py:22-28`
  - **Bug:** `init()` → `get_events()`, with no `register(server)` in between. The kernel watches nothing, so `poll()` never reports the listener.
  - **Gap:** epoll only reports on file descriptors you have asked it to watch. Order: **create → register → wait**.
  - **Hint:** Lesson 2 §3, "Flow" line.

- [ ] **G-03 · `accept()` called on a connected socket**
  - **Where:** `async_tcp_server.py:32-36`
  - **Bug:** `server.accept()` already returns the client connection. Calling `client_socket.accept()` on it raises `OSError: [Errno 22] Invalid argument`. Line 33 re-sets the *server* to non-blocking when the *client* needs it.
  - **Gap:** **Listening socket vs connected socket.** Only the listener accepts. Each `accept()` returns a *new* connected socket, used for `recv`/`send`.
  - **Hint:** You need one `accept()` per readiness event, not two.

- [x] **G-04 · Notifier returns different shapes per backend** — *Obsolete 2026-12-16: project is Linux-only, kqueue removed.*

### Correctness / design (`notifier.py`)

- [x] **G-05 · `init()` and `register()` choose backends differently** — *Obsolete 2026-12-16: one backend (epoll).*

- [ ] **G-06 · The None guard doesn't guard anything**
  - **Where:** `notifier.py:41-44`
  - **Bug:** If `self.poll is None`, the code falls through to `self.poll.control(...)` → `AttributeError`.
  - **Hint:** Raise a clear error early, or make "no backend" impossible.

- [x] **G-07 · Timeouts differ between backends** — *Obsolete 2026-12-16: one backend (epoll).*

- [ ] **G-08 · ABC that enforces nothing**
  - **Where:** `NotifierAbc`
  - **Bug:** No `@abstractmethod`. The base `register(self) -> poll` doesn't match the subclass's `register(self, server)`, and the return type should be `None`.
  - **Gap:** An interface is a contract. Signatures must match across implementations.

- [ ] **G-09 · Setup split into two steps (`__init__` + `init()`)**
  - **Bug:** You can forget to call `.init()` and get a notifier with `poll = None`.
  - **Hint:** Do the setup in `__init__`.

- [ ] **G-10 · Naming / typing noise**
  - The type alias `poll` reuses the attribute name `self.poll` and looks like `select.poll`. `listern_event` is misspelled. L48/L52 need formatting.
  - The many `# type:ignore` comments come from annotating with `select.epoll`, which doesn't exist on macOS. Think about how to type something platform-specific.

### Server (`async_tcp_server.py`)

- [ ] **G-11 · Backlog misunderstood**
  - **Where:** `MAX_ACTIVE_CONNECTION = 63556` (typo for 65535?)
  - **Gap:** The `listen(backlog)` value is the **queue of connections not yet accepted**, not a cap on active connections. The kernel lowers it to `somaxconn` (128 by default on macOS).

- [ ] **G-12 · Unused variables:** `notify_poll` (L25), `client_fd` (L35), `addr`. `ruff check` flags these (F841).

- [ ] **G-13 · No cleanup**
  - The listener and the poll object are never closed, e.g. on Ctrl-C.
  - **Hint:** `try/finally` around the loop.

- [ ] **G-14 · Logger set up but unused**
  - `logging = RLogger(...)` hides the name of the standard `logging` module, and the code calls `print` instead.

### Logger (`r_logger.py`)

- [ ] **G-15 · Handler added on every call**
  - **Bug:** `info()` adds a new `StreamHandler` each time, so the Nth message prints N times.
  - **Gap:** Loggers are global singletons per name. Configure them once.

- [ ] **G-16 · Debug can never print**
  - `_debug_handler` sets the level to INFO and then calls `.debug()`.

### Repo hygiene

- [ ] **G-17 · 10.7 MB binary committed:** `kind` (Mach-O). Remove it, add it to `.gitignore`. Once pushed, it stays in the history unless you rewrite it.
- [ ] **G-18 · `make test` broken:** `pytest --cov just_one_sql` has the wrong package name, and `pytest-cov` isn't a dependency. There are no tests yet.
- [ ] **G-19 · Stray config:** `__init__.py` at the repo root, and the `ty` override for `src/legacy/**`, which doesn't exist.

### Suggested order
G-01 → G-02 → G-03 → G-04, then check: run `nc localhost 3001` in two terminals. Each connection should print `accepting connection: ...` once, and the server should keep running.

---

## Review 2 — 2026-12-26 — uncommitted rewrite: `Epoll` class + `start()` (working tree)

Reproduced on macOS with a fake `select.epoll`. Fix in this order.

- [x] **G-20 · `register()` silently does nothing → kernel watches nothing** — *Fixed 2026-12-27: epoll created in `__init__`, so `register` always reaches the kernel.*
  - **Where:** `notifier.py:21-23`, called from `async_tcp_server.py:25`
  - **Bug:** The epoll is created only when someone *reads* `.epoll`. `register()` reads `self.ep`, which is still `None`, so the guard skips the call. Nothing is registered, and no error is raised.
  - **Gap:** A lazy property only runs when you go *through* it. Internal methods that read the backing field bypass it. This is G-02 again, but hidden by a `None` guard (same family as G-06).
  - **Hint:** Inside the class, which name makes the epoll exist: `self.ep` or `self.epoll`?

- [x] **G-21 · `start()` returns → process exits** — *Fixed 2026-12-28: `while True` + `ep.wait(1.0)` + accept. Verified on macOS with a `select.poll` stand-in; run the 0007 Docker checker to confirm on epoll.*
  - **Where:** `async_tcp_server.py:15-25`
  - **Bug:** There's no `while True` wait loop any more. `start()` ends after `register`, `main()` returns, and the process exits. The listener is garbage-collected and closed.
  - **Gap:** An event loop is *create → register → wait forever*. Redis's `aeMain` is a loop that only stops on `stop`.
  - **Hint:** What did the old loop call each turn, and where does that method live now?
  - **Lesson:** [0007 · The loop that keeps the server alive](../teach/lessons/0007-the-loop-that-keeps-the-server-alive.html). Verified symptom in Docker: `Restarting (0)`, banner repeats, `Connection refused`. Check: `docs/teach/assets/check_accept_loop.py`.

- [x] **G-22 · Setter attached to the wrong name** — *Fixed 2026-12-27 (setter is now `def epoll`).*
  - **Where:** `notifier.py:16-17`
  - **Bug:** `@epoll.setter` returns a *new* property, and Python binds it to `set_epoll`. `epoll` stays read-only: `e.epoll = x` raises `AttributeError: property 'epoll' of 'Epoll' object has no setter`.
  - **Gap:** A decorator's result is bound to the name of the `def` under it. The property docs say to give the setter the same name as the property.
  - **Hint:** Lesson 0004 §5, and the [property docs](https://docs.python.org/3/library/functions.html#property).

- [x] **G-23 · Setter logic is inverted** — *Fixed 2026-12-27 by design: no setter, so replacing a live epoll raises `AttributeError`.*
  - **Where:** `notifier.py:18-19`
  - **Bug:** It assigns only when an epoll *already exists*, which silently replaces a live one and drops every registration. On a fresh object it does nothing. It accepts any type (`"junk"` is stored).
  - **Gap:** It's the reverse of the 0006 contract: refuse to replace a live epoll, reject wrong types.
  - **Hint:** Lesson 0006 §1, the last row of the table.

- [x] **G-24 · `modify()` calls `register()`** — *Fixed 2026-12-27 (calls `self.ep.modify`).*
  - **Where:** `notifier.py:27`
  - **Bug:** On an already-registered fd this is `EPOLL_CTL_ADD` again, so you get `FileExistsError: [Errno 17] File exists`.
  - **Gap:** ADD, MOD and DEL are three different `epoll_ctl` operations ([man7](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html)).
  - **Hint:** `select` docs, the epoll objects section.

- [x] **G-25 · `ep = None` is a class attribute** — *Fixed 2026-12-27 (moved into `__init__`).*
  - **Where:** `notifier.py:5`
  - **Bug:** It works today only because `self.ep = …` writes to the instance dict and shadows it. If anything ever assigns `Epoll.ep = …`, every instance shares that one epoll.
  - **Gap:** Lesson 0004's ladder, step 4 (plain class attribute) vs step 2 (instance dict).
  - **Hint:** Where should per-instance state be set up?

- [x] **G-26 · Server bypasses the wrapper; names are swapped** — *Fixed 2026-12-27: server calls `ep.register(...)`.*
  - **Where:** `async_tcp_server.py:23-26`
  - **Bug:** `ep = Epoll()` is the *wrapper*, and `epoll = ep.epoll` is the *raw* `select.epoll`. Inside the class it's the other way round: `self.ep` is the raw object. Then `epoll.register(...)` calls the kernel object directly, so the wrapper's `register` never runs.
  - **Gap:** If callers reach through a wrapper, its guards and future logic (logging, tracking fds) never run. Names should say which layer you're holding.
  - **Hint:** After this line, which object should the server talk to: the wrapper or the raw epoll?

Re-review 2026-12-27: `fd=`/`eventmask=` keywords are fine (CPython 3.12 `select.epoll.register` is keyword-capable). `ty check src` passes.

- [x] **G-27 · Property and its storage share one name → `RecursionError`** — *Fixed 2026-12-27: value stored as `self._notify`.*
  - **Where:** `notifier.py:6-20` (2026-12-27 rename `ep` → `notify`)
  - **Bug:** `self.notify` inside the `notify` getter/setter calls the property again. `Epoll()` itself crashes: `__init__` line 6 → setter line 19 → getter line 12 → line 12 … until `RecursionError`. `ty` also flags line 6 (`None` passed to a setter typed `select.epoll`).
  - **Gap:** A property is a data descriptor, so it wins over `__dict__` for *every* `self.notify` read and write, including the ones inside it. Lesson 0006, trap 4.
  - **Hint:** The worked `Port` example stores under `"_" + name`. One public name for callers, one private name for the value.
  - **Re-review 2026-12-27:** `__init__` removed, so `Epoll()` now succeeds, but the recursion moved: the first `.notify` read (`async_tcp_server.py:24`), `register`, `modify` and any assignment all hit `RecursionError`. Root cause unchanged: one name for both the property and its value.

- [ ] **G-28 · Dead `None` guards; no `close()`** — *Partly 2026-12-27: guard gone from `modify`, still in `register`; no `close()` yet.*
  - **Where:** `notifier.py:15, 19`
  - **Bug:** `self._notify` is set in `__init__` and can't be reassigned, so `is not None` is always true. The guards are dead code that suggests a state that can't happen. There is also no way to close the epoll fd.
  - **Gap:** Once an invariant is guaranteed by construction, remove the checks for its absence. Every fd you open needs an owner that closes it (Redis: `aeApiFree` → `close(state->epfd)`).
  - **Hint:** Delete the guards; add a `close()` the server calls on shutdown.

Note: lesson 0006's checker expects `Notifier.poll`. After this rewrite it can't import the module, so tell your teacher whether the descriptor plan still stands.

---

## Review 3 — 2026-12-28 — echo loop in `start()` (working tree)

Run on macOS against the real server code with `select.poll` behind the epoll API (same masks, same level-triggered semantics). Errno numbers below are macOS; on Linux they're 104 (`ECONNRESET`) and 11 (`EAGAIN`).

- [ ] **G-29 · Hang-up never handled → 100% CPU spin + fd leak** — *Mostly 2026-12-28 (3rd): hang-up now closes the socket and the loop goes idle (checker 3/6). Missing: unregister before close (relies on epoll(7) Q6 auto-removal), forget from `connections`, dead `data is not None` send. Earlier (2nd): `len(data) == 0` → unregister → close, in the right order. Still missing step 3 (forget: `connections` keeps the dead socket), line 42 still sends `b''`, and reset (G-30) isn't routed here. Blocked by G-33.*
  - **Where:** `async_tcp_server.py:41`
  - **Bug:** `recv()` never returns `None`. On hang-up it returns `b''`, so `data is not None` is always true and the closed client stays registered. EOF stays "readable", so level-triggered epoll reports it on every poll. Measured: idle loop 1 `wait()`/s; after one client closes, **140,700 `wait()`/s**. The fd is never unregistered or closed.
  - **Gap:** Lesson 0003 lab line 6: hang-up = `EPOLLIN` + `recv` → `b''`. Level-triggered (lab line 5) means "unhandled = reported again, forever".
  - **Hint:** What's the falsy value `recv` returns, and what three things must happen to that client (0003 lab line 7: in which order)?
  - **Lesson:** [0008 · Every client ends: clean it up once](../teach/lessons/0008-every-client-ends-clean-up-once.html). Check: `uv run python docs/teach/assets/check_client_lifecycle.py`.

- [ ] **G-30 · One client's reset kills the whole server**
  - **Where:** `async_tcp_server.py:39`
  - **Bug:** A client that closes with RST makes `recv` raise `ConnectionResetError`. Nothing catches it, so `start()` dies, along with every other client.
  - **Gap:** The single-threaded loop's contract: *no* per-client error may escape the loop. This is the mission's "what one bad step costs every client".
  - **Hint:** Which exceptions belong to *this client*, and what's the same cleanup as G-29?
  - **Lesson:** [0008 · Every client ends: clean it up once](../teach/lessons/0008-every-client-ends-clean-up-once.html). Check: `uv run python docs/teach/assets/check_client_lifecycle.py`.

- [x] **G-31 · `and` instead of `&` on the mask** — *Fixed 2026-12-28: `event & select.EPOLLIN`. Optional: add `EPOLLERR | EPOLLHUP` like Redis's aeApiPoll.*
  - **Where:** `async_tcp_server.py:37`
  - **Bug:** `event and select.EPOLLIN` returns `EPOLLIN` (truthy) for *any* non-zero event, e.g. `16` (`EPOLLHUP`) or `4` (`EPOLLOUT`). The test never fails.
  - **Gap:** Masks are bit sets: test a bit with `&` (lesson 0003: "test bits with `&`, never `==`"; and never `and`).
  - **Hint:** Print `16 and 1` vs `16 & 1`.

- [ ] **G-32 · `sendall` on a non-blocking socket crashes when the client doesn't read**
  - **Where:** `async_tcp_server.py:42`
  - **Bug:** A client that sends without reading fills its receive buffer, then the server's send buffer. Then `sendall` raises `BlockingIOError`, and the server dies. Measured: crash after the client sent 591 KiB.
  - **Gap:** On a non-blocking socket, "can't send now" is an error, not a wait. Redis keeps a per-client output buffer and registers `EPOLLOUT` only while it has bytes left (lesson 0003 lab line 4a).
  - **Hint:** This is Lesson 3 material. For now, know *why* it fails.

- [ ] **Minor:** `recv(4905)` (probably meant 4096; harmless). G-28's guard is still in `register`.

---

## Review 4 — 2026-12-28 — `unregister` + outer `try`

- [ ] **G-33 · `Epoll.unregister` closes the whole epoll** — *Core fixed 2026-12-28 (4th): `unregister` no longer closes; new `close()` does. Still open: every error re-raised as a plain `Exception`.*
  - **Where:** `notifier.py:27-32`
  - **Bug:** `self._notify.close()` closes the *epoll instance*, not the client. After the first client leaves, the kernel watches nothing: the next `wait()` raises `ValueError: I/O operation on closed epoll object`. The `except Exception: raise Exception(...)` then replaces the real error type with a plain `Exception`, so callers can't catch `ConnectionError`/`ValueError` specifically.
  - **Gap:** One epoll for the server's lifetime (lesson 0006 §1); `unregister` = `EPOLL_CTL_DEL` for *one* fd. Closing the *client socket* is the caller's step 2.
  - **Hint:** What should `unregister` do: one syscall, or two? Which object owns closing the client socket? And where *does* closing the epoll belong?
  - **Re-review 2026-12-28 (3rd):** still in `notifier.py`. The hang-up path stopped calling `unregister` (works around it, kernel auto-removes the closed fd), but the `else:` branch still calls it and would close the epoll. Earlier: First hang-up → `unregister` closes epoll → next `wait()` raises `ValueError` → outer `except` calls `unregister(listener)` → `ValueError` again → re-raised as `Exception: failed to close fd=3`, which escapes `start()`. Checker: 1 / 6.

- [ ] **G-34 · `try/except Exception` around the whole loop turns one client's error into a quiet shutdown**
  - **Where:** `async_tcp_server.py:27, 46-48`
  - **Bug:** A reset client makes `recv` raise `ConnectionResetError`. It's caught *outside* the `while`, so the loop ends, the listener is closed, and `start()` returns normally. Checker: "start() returned without raising". In Docker that's `Restarting (0)` again (G-21), with no log line saying why.
  - **Gap:** Lesson 0008 §3: no per-client error may escape the loop. Catch *per client*, inside the `for`; catch `ConnectionError`, not `Exception`. Shutdown cleanup (unregister listener, close epoll, close listener) is right, but it belongs in `finally`.
  - **Hint:** Draw where each exception should stop: around one client's `recv`/`sendall`, or around the server?

---

## Review 5 — 2026-12-28 — new `Epoll.close()`

- [x] **G-35 · Syntax error: `def close(self, fd:int)` has no `:`** — *Fixed 2026-12-28 (colon + `-> None`).* (`notifier.py:36`). Nothing imports, so the server can't start. Same family as G-01. **Hint:** `uv run ty check src` or `python -m py_compile` before saving the review request.
- [ ] **G-36 · Wrapper error handling hides the real error**
  - **Where:** `notifier.py:28-35, 37-43`
  - **Bug:** `unregister` turns every failure into `Exception("failed to close fd=…")`, with a message about closing in a method that doesn't close. `except ConnectionError` can't fire, because `epoll.unregister` raises `FileNotFoundError` (not registered), `ValueError` (fd -1 or epoll closed) or `OSError EBADF` (fd already closed). `close()`'s `except Exception as e: raise e` does nothing.
  - **Gap:** Catch only what you can *handle* there. A wrapper that can't recover should let the original exception through, with its type, so the caller's `except` can choose.
  - **Hint:** What would `unregister` look like with no `try` at all?
- [ ] **G-37 · `close(fd)` mixes two jobs**
  - **Where:** `notifier.py:36-41`
  - **Bug:** It unregisters the listener and *then* closes the epoll, inside one `try`. If the unregister fails, the epoll is never closed. Unregistering first is unnecessary anyway: closing the epoll drops its whole watch list. `del self._notify` makes any later `.notify` or `wait()` raise `AttributeError` instead of the clear `ValueError: I/O operation on closed epoll object`.
  - **Hint:** What's the smallest `close()` that can't fail half-way? Does it need an `fd` argument at all?

---

## Review 6 — 2027-01-02 — first draft of the RESP decoder (`core/resp.py`, untracked)

Lesson for this review: [0009 · One frame in, one value out](../teach/lessons/0009-one-frame-in-one-value-out.html). Check: `uv run python docs/teach/assets/check_resp_decoder.py`.

- [x] **G-38 · `read_int64` has no body → `IndentationError`** — *Fixed 2027-01-02: body is `...`, the file compiles.*
  - **Where:** `resp.py:44`
  - **Bug:** The module can't be imported. Same family as G-01 and G-35.
  - **Hint:** `...` is enough until you write it.

- [ ] **G-39 · `bytes` treated as `str`**
  - **Where:** `resp.py:17-25, 35, 36`
  - **Bug:** `data[0]` is an int, so `data[0] == "+"` is always False and every input returns `(None, None)`. `data[pos] != "\r"` is always True, so that loop runs off the end (`IndexError`). `str(data[1:pos])` gives the text `b'O'`.
  - **Gap:** Indexing bytes gives an int, slicing gives bytes, and `.decode()` gives text.
  - **Hint:** Lesson 0009 §0.

- [ ] **G-40 · Wrong value and wrong consumed count in `read_simple_str`**
  - **Where:** `resp.py:33-38`
  - **Bug:** The loop appends a growing *prefix* each turn instead of slicing once. The count is `1 + 2n` but should be `n + 3`. They agree only for `+OK`; `+PONG\r\n` gives 9 instead of 7.
  - **Gap:** The next frame starts where this one stopped, so a wrong count corrupts everything after it. One test example can pass by luck.
  - **Hint:** Find the `\r\n` once. What's the position just after it?

- [ ] **G-41 · `(None, None)` hides three different outcomes**
  - **Where:** `resp.py:15, 28`
  - **Bug:** Null, "not enough bytes yet" and "garbage" can't be told apart, and empty input raises a bare `Exception`.
  - **Gap:** TCP is a stream, so a partial frame is normal. Same theme as G-06/G-20: a fallback that hides a failure.
  - **Hint:** Which of the three should close the client?

- [ ] **G-42 · Errors look like strings; return types are wrong**
  - **Where:** `resp.py:41-47`
  - **Bug:** `read_error` returns the same type as `read_simple_str`, so the caller can't tell `-ERR` from `+OK`. `tuple[str, int]` is wrong for integers, bulk strings (bytes), arrays and nulls.
  - **Hint:** What does redis-py return for `-ERR …` inside an array?

- [ ] **G-43 · Integers, bulk strings and arrays not written; readers take no position**
  - **Where:** `resp.py:30-47`
  - **Bug:** Real clients send arrays of bulk strings, so no real command can be decoded yet. Every reader assumes its frame starts at index 0, which can't work for an array's second element.
  - **Gap:** Recursive descent: `reader(data, pos) → (value, next_pos)`.
  - **Hint:** Lesson 0009 §4.

- [ ] **G-44 · Still to come (not this lesson):** a buffer per client, a loop for several frames in one `recv`, an encoder for replies, limits on length and nesting, pytest tests. Connecting it to the server needs G-29, G-30 and G-34 fixed first.

---

## Review 7 — 2027-01-02 — first look at testing

Lesson for this review: [0010 · Test epoll without epoll](../teach/lessons/0010-test-epoll-without-epoll.html). Check: `uv run python docs/teach/assets/check_notifier_tests.py`.

- [ ] **G-45 · `notifier.py` can't be imported on macOS**
  - **Where:** `notifier.py:11`
  - **Bug:** `-> select.epoll` raises `AttributeError` during import, so no test on the Mac can even load `Epoll`.
  - **Gap:** On Python 3.12, annotations are evaluated when `def` runs. pytest imports test files while collecting, before any fixture can patch anything.
  - **Hint:** Which `from __future__ import …` postpones annotations?

- [ ] **G-46 · `make test` can't work**
  - **Where:** `Makefile:27`
  - **Bug:** It calls bare `pytest` (not found unless the venv is active), passes `--cov` (pytest-cov isn't a dev dependency), and measures `just_one_sql`, which is a different project.
  - **Gap:** Same as G-01: a command nobody has run is a guess.
  - **Hint:** What do you type by hand to run pytest here?

---

## Recurring themes (update as patterns repeat)

| Theme | Seen in | Count |
|---|---|---|
| Listening vs connected socket | G-03 | 1 |
| Abstraction leaks backend details | G-04, G-05, G-08 | 3 |
| Commit without running | G-01, G-35, G-38, G-46 | 4 |
| Guard or fallback hides a failure | G-06, G-20, G-41 | 3 |
| `bytes` treated as `str` | G-39 | 1 |
| Never registered / never waits | G-02, G-20, G-21 | 3 |
| Caller reaches past the abstraction | G-26 | 1 |
| Descriptor reads/writes its own public name | G-27 | 1 |
| One client's failure escapes the loop | G-30, G-32, G-34 | 3 |
| Level-triggered: unhandled readiness repeats forever | G-29 | 1 |
