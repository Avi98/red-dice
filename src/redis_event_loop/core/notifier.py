import select
import socket
from abc import ABC


class NotifierAbc(ABC):
    def __init__(self) -> None:
        self.poll: select.epoll | None = None

    def register(
        self,
    ) -> select.epoll:
        pass

    def get_events(
        self,
    ) -> list[tuple[int, int]]:  # type:ignore
        pass

    @property
    def notifier(
        self,
    ):
        return self.poll


class Notifier(NotifierAbc):
    def init(
        self,
    ) -> None:
        self.poll = select.epoll()

    def get_events(
        self,
    ) -> list[tuple[int, int]]:
        if self.poll is None:
            return []
        return self.poll.poll(timeout=1.0)

    def register(self, server: socket.socket):
        if self.poll is not None:
            self.poll.register(server.fileno(), select.EPOLLIN)
