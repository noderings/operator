"""Tests for the shared noderings_metrics helper."""

from __future__ import annotations

import socket
import urllib.request

import pytest
from prometheus_client import REGISTRY

from noderings_metrics import (
    COMPONENT_CONSOLE,
    COMPONENT_OPERATOR,
    DRIVER_PROXMOX,
    DRIVER_PTERODACTYL,
    METRICS_ADDR_ENV,
    start_metrics_server,
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _listen_via_env(monkeypatch: pytest.MonkeyPatch) -> int:
    """Bind using NODERINGS_METRICS_ADDR, retrying if the port is taken.

    start_http_server opens its own socket, so the probe socket cannot be reused.
    Closing it and retrying on Address-in-use is the race we can close.
    """
    last_error: OSError | None = None
    for _ in range(8):
        port = _free_port()
        monkeypatch.setenv(METRICS_ADDR_ENV, f"127.0.0.1:{port}")
        try:
            start_metrics_server(component=COMPONENT_OPERATOR, driver=DRIVER_PROXMOX)
        except OSError as exc:
            last_error = exc
            continue
        return port
    raise AssertionError(f"could not bind a metrics port: {last_error}")


def _component_up_samples() -> list:
    return [
        sample
        for metric in REGISTRY.collect()
        if metric.name == "noderings_component_up"
        for sample in metric.samples
        if sample.name == "noderings_component_up"
    ]


def test_start_metrics_server_rejects_blank_labels() -> None:
    with pytest.raises(ValueError, match="component and driver"):
        start_metrics_server(component="", driver=DRIVER_PROXMOX, addr="127.0.0.1:1")
    with pytest.raises(ValueError, match="component and driver"):
        start_metrics_server(component="  ", driver="  ", addr="127.0.0.1:1")


def test_start_metrics_server_rejects_bad_address() -> None:
    with pytest.raises(ValueError):
        start_metrics_server(
            component=COMPONENT_OPERATOR,
            driver=DRIVER_PROXMOX,
            addr="not-a-port",
        )


def test_listens_on_env_addr_and_second_call_does_not_rebind(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    port = _listen_via_env(monkeypatch)

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2) as resp:
        body = resp.read().decode("utf-8")

    assert "noderings_component_up" in body
    assert f'component="{COMPONENT_OPERATOR}"' in body
    assert f'driver="{DRIVER_PROXMOX}"' in body

    # Port 1 is privileged. A second start that tried to bind it would fail.
    start_metrics_server(
        component=COMPONENT_CONSOLE,
        driver=DRIVER_PTERODACTYL,
        addr="127.0.0.1:1",
    )

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2) as resp:
        body = resp.read().decode("utf-8")

    assert f'component="{COMPONENT_CONSOLE}"' in body
    assert f'driver="{DRIVER_PTERODACTYL}"' in body

    operator = [
        sample
        for sample in _component_up_samples()
        if sample.labels.get("component") == COMPONENT_OPERATOR
        and sample.labels.get("driver") == DRIVER_PROXMOX
    ]
    assert operator
    assert operator[0].value == 1.0
