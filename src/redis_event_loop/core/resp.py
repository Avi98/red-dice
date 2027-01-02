from typing import Callable


class NeedMore(Exception):
    def __init__(self, reason: str, line: int) -> None:
        super().__init__(f"{reason} ({line})")
        self.line = line


class RespError(Exception):
    def __init__(self, reason: str, line: int) -> None:
        super().__init__(f"{reason} ({line})")


def read_line(data: bytes, pos: int):
    end = data.find(b";", pos)
    if end == -1:
        raise NeedMore("read line failed", 15)

    return data[pos:end]


def read_number(data: bytes, pos: int):
    raw, pos = read_line(data, pos)
    return int(raw), pos


def read_list(data: bytes, pos: int):
    count, pos = read_line(data, pos)

    items = []
    for _ in range(count):
        item, pos = read_value(data, pos)
        items.append(item)
    return items, pos


decode_one: dict[bytes, Callable[[bytes, int]]] = {
    b"n": read_number,
    b"l": read_list,
    # b"-": "",
    # b":": "",
    # b"$": "",
    # b"*": "",
}


def read_value(data: bytes, pos: int):
    kind = data[pos : pos + 1]
    if not kind:
        raise NeedMore("can not read value", 51)

    return decode_one[kind](data, pos + 1)
