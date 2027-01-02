"""Checker for lesson 0009: does Decode read exactly one RESP2 frame?

Run from the repo root (pure Python, no Docker, no sockets):

    uv run python docs/teach/assets/check_resp_decoder.py

It checks the contract proposed in lesson 0009:
  Decode().main(data) -> (value, consumed)
  raises Incomplete     when `data` is the start of a valid frame
  raises ProtocolError  when `data` can never become a valid frame
  values: + str · - RespError (returned, not raised) · : int · $ bytes · * list
          null ($-1 / *-1) is None
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

REPO_SRC = Path(os.environ.get("CHECK_SRC", Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(REPO_SRC))

try:
    from redis_event_loop.core import resp as mod
except SyntaxError as e:  # IndentationError is a SyntaxError
    print(f"✗ resp.py doesn't compile: {type(e).__name__}: {e.msg} (line {e.lineno})")
    print("    → every method needs a body, even if it's only `...` (G-38)")
    print("\n0 / 10 passed")
    sys.exit(1)

missing = [n for n in ("Decode", "Incomplete", "ProtocolError", "RespError") if not hasattr(mod, n)]
if missing:
    print(f"✗ resp.py doesn't define: {', '.join(missing)}")
    print("    → lesson 0009, section 3: the contract. Three outcomes need three names. (G-41)")
    print("\n0 / 10 passed")
    sys.exit(1)

Incomplete, ProtocolError, RespError = mod.Incomplete, mod.ProtocolError, mod.RespError


def decode(data: bytes) -> Any:  # noqa: ANN401
    return mod.Decode().main(data)


def same(got: object, want: object) -> bool:
    """Equal in value *and* type, all the way down (b'1' != '1', True != 1)."""
    if type(got) is not type(want):
        return False
    if isinstance(got, list) and isinstance(want, list):
        return len(got) == len(want) and all(map(same, got, want))
    return got == want


def expect(data: bytes, value: object) -> None:
    try:
        got = decode(data)
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"{data!r} raised {type(e).__name__}: {e}") from e
    assert isinstance(got, tuple) and len(got) == 2, (
        f"{data!r} returned {got!r}, want a (value, consumed) pair"
    )
    assert same(got[0], value), f"{data!r}: value is {got[0]!r}, want {value!r}"
    assert got[1] == len(data), f"{data!r}: consumed is {got[1]}, want {len(data)}"


def expect_raises(data: bytes, exc: type[BaseException]) -> None:
    try:
        got = decode(data)
    except Exception as e:  # noqa: BLE001
        assert isinstance(e, exc), (
            f"{data!r} raised {type(e).__name__}, want {exc.__name__}"
        )
        return
    raise AssertionError(f"{data!r} returned {got!r}, want {exc.__name__}")


def simple_strings() -> None:
    expect(b"+OK\r\n", "OK")
    expect(b"+PONG\r\n", "PONG")
    expect(b"+\r\n", "")


def integers() -> None:
    for raw, n in ((b":0", 0), (b":1000", 1000), (b":-7", -7), (b":+5", 5)):
        expect(raw + b"\r\n", n)


def errors_are_not_strings() -> None:
    raw = b"-ERR unknown command\r\n"
    value, used = decode(raw)
    assert isinstance(value, RespError), (
        f"got a {type(value).__name__}: the caller can't tell -ERR from +OK. (G-42)"
    )
    assert "ERR unknown command" in str(value), f"the message is lost: {value!r}"
    assert used == len(raw), f"consumed is {used}, want {len(raw)}"


def bulk_strings_are_bytes() -> None:
    expect(b"$5\r\nhello\r\n", b"hello")
    expect(b"$0\r\n\r\n", b"")
    expect(b"$4\r\na\r\nb\r\n", b"a\r\nb")
    expect(b"$3\r\n\xff\x00\xfe\r\n", b"\xff\x00\xfe")


def nulls() -> None:
    expect(b"$-1\r\n", None)
    expect(b"*-1\r\n", None)


def arrays() -> None:
    expect(b"*0\r\n", [])
    expect(b"*2\r\n$3\r\nGET\r\n$1\r\nk\r\n", [b"GET", b"k"])
    expect(b"*3\r\n:1\r\n$-1\r\n+hi\r\n", [1, None, "hi"])


def nested_arrays() -> None:
    expect(b"*2\r\n*2\r\n:1\r\n:2\r\n*1\r\n$1\r\nx\r\n", [[1, 2], [b"x"]])


def stops_after_one_frame() -> None:
    first = b"*1\r\n$4\r\nPING\r\n"
    value, used = decode(first + b"*1\r\n$4\r\nQU")
    assert same(value, [b"PING"]), f"value is {value!r}, want [b'PING']"
    assert used == len(first), f"consumed is {used}, want {len(first)}"


def every_prefix_is_incomplete() -> None:
    for frame in (
        b"+PONG\r\n",
        b"-ERR x\r\n",
        b":-12\r\n",
        b"$-1\r\n",
        b"$4\r\na\r\nb\r\n",
        b"*2\r\n$3\r\nGET\r\n$1\r\nk\r\n",
        b"*2\r\n*1\r\n:1\r\n+hi\r\n",
    ):
        for cut in range(len(frame)):
            expect_raises(frame[:cut], Incomplete)


def malformed_is_a_protocol_error() -> None:
    for bad in (
        b"?what\r\n",          # unknown type byte
        b":12x\r\n",           # not a number
        b":1_0\r\n",           # int() accepts this, RESP doesn't
        b"$abc\r\n",           # bad length
        b"$-2\r\nhello\r\n",   # only -1 means null
        b"*-2\r\n",
        b"$5\r\nhelloXX",      # the length lies: no CRLF after the data
    ):
        expect_raises(bad, ProtocolError)


CHECKS = [
    simple_strings,
    integers,
    errors_are_not_strings,
    bulk_strings_are_bytes,
    nulls,
    arrays,
    nested_arrays,
    stops_after_one_frame,
    every_prefix_is_incomplete,
    malformed_is_a_protocol_error,
]

passed = 0
for fn in CHECKS:
    hint = ""
    try:
        fn()
    except AssertionError as e:
        hint = str(e)
    except Exception as e:  # noqa: BLE001
        hint = f"{type(e).__name__}: {e}"
    passed += not hint
    print(("✗ " if hint else "✓ ") + fn.__name__.replace("_", " "))
    if hint:
        print(f"    {hint}")

print(f"\n{passed} / {len(CHECKS)} passed")
sys.exit(0 if passed == len(CHECKS) else 1)
