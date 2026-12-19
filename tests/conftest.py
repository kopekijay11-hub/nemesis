"""Suite-wide hermeticity guard: no connection leaves localhost, and the
real Ollama service is unreachable.

Every test that talks to a server starts one on 127.0.0.1 (ephemeral port);
a connection to anything else fails loudly instead of silently reaching the
network, and the default Ollama port is refused so a test can never depend
on a live local model service.
"""

import socket

import pytest

_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_OLLAMA_PORT = 11434
_real_connect = socket.socket.connect


@pytest.fixture(autouse=True)
def _no_external_network(monkeypatch):
    def guarded_connect(self, address):
        host = address[0] if isinstance(address, tuple) else str(address)
        port = address[1] if isinstance(address, tuple) and len(address) > 1 else None
        if port == _OLLAMA_PORT:
            raise OSError(
                "the real Ollama service is unreachable in tests; "
                "start a stub server on an ephemeral port instead"
            )
        if str(host) not in _LOOPBACK:
            raise OSError(f"external network is disabled in tests (tried {host})")
        return _real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
