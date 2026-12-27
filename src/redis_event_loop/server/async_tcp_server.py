import select
import socket

from redis_event_loop.core.notifier import Epoll
from redis_event_loop.r_logger import RLogger

logging = RLogger("ASYNC_TCP_SERVER")

MAX_ACTIVE_CONNECTION = 63556


class AsyncTcpServer:
    def __init__(self) -> None: ...

    def start(self, host: str, port: int) -> None:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.setblocking(False)

        server.bind((host, port))
        server.listen(MAX_ACTIVE_CONNECTION)

        ep = Epoll()
        ep.register(server.fileno(), select.EPOLLIN)

        connections: dict[int, socket.socket] = {}
        try:
            while True:
                events = ep.wait(1.0)

                for fd, event in events:
                    if fd == server.fileno():
                        conn, addr = server.accept()
                        conn.setblocking(False)
                        ep.register(conn.fileno(), select.EPOLLIN)
                        connections[conn.fileno()] = conn

                    elif event & select.EPOLLIN:
                        conn = connections[fd]
                        data = conn.recv(4905)

                        if data is not None:
                            conn.sendall(data)
                        if len(data) == 0:
                            conn.close()
                    else:
                        ep.unregister(fd)
        except Exception:
            ep.close(fd=server.fileno())
            server.close()
