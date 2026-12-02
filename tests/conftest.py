"""Project-level pytest configuration and safety checks."""

from __future__ import annotations

import socket

import pytest

_SOCKET_FILENO_ARGC = 4


@pytest.fixture(autouse=True)
def no_socket_access() -> None:
    """Fail any test that opens a socket or attempts outbound network access."""
    real_socket = socket.socket

    def guarded_socket(*args: object, **kwargs: object) -> socket.socket:
        family = args[0] if args else kwargs.get("family", socket.AF_INET)
        has_fileno = len(args) >= _SOCKET_FILENO_ARGC or kwargs.get("fileno") is not None
        if family == socket.AF_UNIX and has_fileno:
            return real_socket(*args, **kwargs)  # type: ignore[arg-type]
        message = "tests must not open sockets"
        raise AssertionError(message)

    socket.socket = guarded_socket  # type: ignore[misc]
    try:
        yield
    finally:
        socket.socket = real_socket
