"""Suite-wide hermeticity guard: no connection leaves localhost.

Every test that talks to a server starts one on 127.0.0.1; a connection to
anything else fails loudly instead of silently reaching the network.
"""

import socket

import pytest

_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_real_connect = socket.socket.connect


@pytest.fixture(autouse=True)
def _no_external_network(monkeypatch):
    def guarded_connect(self, address):
        host = address[0] if isinstance(address, tuple) else str(address)
        if str(host) not in _LOOPBACK:
            raise OSError(f"external network is disabled in tests (tried {host})")
        return _real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
