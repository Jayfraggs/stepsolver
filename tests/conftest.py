"""Project-level pytest configuration and safety checks."""

from __future__ import annotations

import socket

import pytest


@pytest.fixture(autouse=True)
def no_socket_access() -> None:
    """Fail any test that opens a socket or attempts outbound network access."""
    real_socket = socket.socket

    def guarded_socket(*args: object, **kwargs: object) -> socket.socket:
        message = "tests must not open sockets"
        raise AssertionError(message)

    socket.socket = guarded_socket
    try:
        yield
    finally:
        socket.socket = real_socket
