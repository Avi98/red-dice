from __future__ import annotations

from typing import Any


class DataDescriptor:
    def __get__(self, instance: DataDescriptor, owner: Any) -> str:
        return "Descriptor Value"

    def __set__(self, instance: DataDescriptor, value: str) -> str:
        return "Set Instance Value"


class User:
    name = DataDescriptor()


if __name__ == "__main__":
    user = User()
    user.__dict__["name"] = "hi disc"

    print(f"{user.name}")
