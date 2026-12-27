import select
import socket

ep = select.epoll()
srv = socket.socket()
srv.bind(("127.0.0.1", 0))
srv.listen()
srv.setblocking(False)

# 1. Wait on an empty epoll, without blocking
print("1:", ep.poll(0))

# 2. Register the listener for readable, then two clients connect
ep.register(srv.fileno(), select.EPOLLIN)
c1 = socket.create_connection(srv.getsockname())
c2 = socket.create_connection(srv.getsockname())
print("2:", ep.poll(1.0), "listener fd:", srv.fileno())

# 3. Register the listener a second time
try:
    ep.register(srv.fileno(), select.EPOLLIN)
except OSError as err:
    print("3:", type(err).__name__, err)

# 4. Accept; watch the client for read AND write; then the client sends 6 bytes
conn, _ = srv.accept()
srv.accept()
ep.register(conn.fileno(), select.EPOLLIN | select.EPOLLOUT)
mine = lambda: [m for fd, m in ep.poll(1.0) if fd == conn.fileno()]
print("4a:", mine())
c1.sendall(b"PING\r\n")
print("4b:", mine())

# 5. Switch to read-only interest; wait twice without reading
ep.modify(conn.fileno(), select.EPOLLIN | select.EPOLLRDHUP)
print("5:", mine(), mine())

# 6. Read, then the client hangs up
conn.recv(100)
c1.close()
m = mine()[0]
print("6:", m, bool(m & select.EPOLLIN), bool(m & select.EPOLLRDHUP), conn.recv(100))

# 7. Stop watching, then try again (and try to modify)
ep.unregister(conn.fileno())
for call in (
    lambda: ep.unregister(conn.fileno()),
    lambda: ep.modify(conn.fileno(), select.EPOLLIN),
):
    try:
        call()
    except OSError as err:
        print("7:", type(err).__name__, err)
