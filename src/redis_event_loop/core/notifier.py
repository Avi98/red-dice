import select
import socket
from abc import ABC

type poll = select.epoll | select.kqueue  # type:ignore


class NotifierAbc(ABC):
    def __init__(self) -> None:
        self.poll: poll | None = None  # type:ignore

    def register(
        self,
    ) -> poll:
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
        if hasattr(select, "epoll"):
            self.poll = select.epoll()  # type:ignore
        elif hasattr(select, "kqueue"):
            self.poll = select.kqueue()  # type:ignore

    def get_events(
        self,
    ) -> list[tuple[int, int]]:
        if self.poll is not None and hasattr(self.poll, "poll"):
            return self.poll.poll(timeout=1.0)  # type:ignore

        return self.poll.control(None, 64, None)  # type:ignore

    def register(self, server: socket.socket):
        if hasattr(select, "kqueue"):
            listern_event =select.kevent(
                server.fileno(), filter=select.KQ_FILTER_READ, flags=select.KQ_EV_ADD
            )
            if self.poll is not None:
                self.poll.control([listern_event],0)

        elif hasattr(select, 'epoll'):
             self.
