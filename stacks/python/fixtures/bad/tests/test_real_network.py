# expect: test SocketBlockedError
import socket


def test_calls_out():
    socket.create_connection(("api.anthropic.com", 443), timeout=5)
