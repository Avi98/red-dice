import select


class Epoll:
    def __init__(self) -> None:
        self._notify = select.epoll()

    @property
    def notify(
        self,
    ) -> select.epoll:
        return self._notify

    def register(self, fd: int, event_type: int) -> None:
        if self._notify is not None:
            self._notify.register(fd=fd, eventmask=event_type)

    def modify(self, fd: int, event_type: int) -> None:
        self._notify.modify(fd, event_type)

    def wait(
        self,
        timeout: float,
    ) -> list[tuple[int, int]]:
        return self._notify.poll(timeout=timeout)
