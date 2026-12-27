# Mission: Redis internals, by rebuilding its event loop in Python

## Why
Use and debug Redis better at work by understanding how its single-threaded event loop actually behaves: what the kernel is asked to watch, what blocks, and what one slow step costs every client.

## Success looks like
- Explain, from your own code, how Redis's `ae` loop registers fds and waits for readiness on epoll (Linux)
- Run a Python server in Docker (Linux/epoll) that accepts many clients without blocking
- Look at a Redis latency or "too many connections" problem and say which part of the loop is involved

## Constraints
- Linux only (changed 2026-12-16, see learning-records/0001): code targets epoll; on the macOS dev machine it runs in Docker (colima). Type checkers are set to Linux in `pyproject.toml`
- Raw `select.epoll`, no `selectors` or `asyncio`
- Existing Markdown course in `docs/lessons/`; bugs tracked in `docs/lessons/gaps-and-mistakes.md`

## Out of scope
- Redis clustering, replication, modules (for now)
- Production-grade performance tuning of the Python server
