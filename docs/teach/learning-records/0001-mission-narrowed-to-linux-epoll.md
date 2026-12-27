# Mission narrowed to Linux (epoll) only

On 2026-12-16 the user decided to make the project Linux-only. Production and the Docker image are Linux, and keeping a kqueue branch was adding cross-platform friction (lint errors on macOS, `hasattr` branches, `# type:ignore`s). Future lessons teach epoll only. On the Mac, code runs in Docker (colima), and pyright/ty are set to `python-platform = linux` in `pyproject.toml`.

**Implications:** Lesson 0002 (kqueue) and the kqueue reference sheets were deleted on 2026-12-16; 0003 was rewritten as epoll-only. Lesson 0001 still has kqueue content. Don't quiz kqueue syntax any more. See [[MISSION.md]].

**Update 2026-12-26:** At the user's request, kqueue was removed from *all* course docs, not only the HTML lessons: the Markdown lessons 1–2, both READMEs and RESOURCES.md. Lesson 0001 had already been cleaned. Gaps G-04, G-05 and G-07 are marked obsolete.
