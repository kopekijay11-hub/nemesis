"""Suite-wide hermeticity guard: no connection or DNS lookup leaves localhost,
and the real Ollama service is unreachable.

Every test that talks to a server starts one on 127.0.0.1 (ephemeral port);
a connection, datagram send, or DNS resolution for anything else fails loudly
instead of silently reaching the network, and the default Ollama port is refused
so a test can never depend on a live local model service.
"""

import socket

import pytest

_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_OLLAMA_PORT = 11434
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_sendto = socket.socket.sendto
_real_create_connection = socket.create_connection
_real_getaddrinfo = socket.getaddrinfo


def _check_target(host, port=None) -> None:
    if port == _OLLAMA_PORT:
        raise OSError(
            "the real Ollama service is unreachable in tests; "
            "start a stub server on an ephemeral port instead"
        )
    if host is not None and str(host) not in ("", *_LOOPBACK):
        raise OSError(f"external network is disabled in tests (tried {host})")


@pytest.fixture(autouse=True)
def _no_external_network(monkeypatch):
    def guarded_connect(self, address):
        host = address[0] if isinstance(address, tuple) else str(address)
        port = address[1] if isinstance(address, tuple) and len(address) > 1 else None
        _check_target(host, port)
        return _real_connect(self, address)

    def guarded_connect_ex(self, address):
        host = address[0] if isinstance(address, tuple) else str(address)
        port = address[1] if isinstance(address, tuple) and len(address) > 1 else None
        _check_target(host, port)
        return _real_connect_ex(self, address)

    def guarded_sendto(self, data, *args):
        address = args[-1] if args else None
        if isinstance(address, tuple):
            _check_target(address[0], address[1] if len(address) > 1 else None)
        return _real_sendto(self, data, *args)

    def guarded_create_connection(address, *args, **kwargs):
        host, port = address[0], address[1]
        _check_target(host, port)
        return _real_create_connection(address, *args, **kwargs)

    def guarded_getaddrinfo(host, port, *args, **kwargs):
        _check_target(host, port if isinstance(port, int) else None)
        return _real_getaddrinfo(host, port, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    monkeypatch.setattr(socket.socket, "sendto", guarded_sendto)
    monkeypatch.setattr(socket, "create_connection", guarded_create_connection)
    monkeypatch.setattr(socket, "getaddrinfo", guarded_getaddrinfo)
