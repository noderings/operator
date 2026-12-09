"""Shared Prometheus /metrics helper for NodeRings Kopf operators and console."""

from __future__ import annotations

import logging
import os
import threading
from typing import Final

from prometheus_client import Gauge, start_http_server

_LOG = logging.getLogger(__name__)

DEFAULT_METRICS_ADDR: Final = "0.0.0.0:9090"
CONSOLE_METRICS_ADDR: Final = "0.0.0.0:9231"
METRICS_ADDR_ENV: Final = "NODERINGS_METRICS_ADDR"

COMPONENT_OPERATOR: Final = "operator"
COMPONENT_CONSOLE: Final = "console"
DRIVER_PROXMOX: Final = "proxmox"
DRIVER_VIRTFUSION: Final = "virtfusion"
DRIVER_SOLUSVM: Final = "solusvm"
DRIVER_PTERODACTYL: Final = "pterodactyl"

_COMPONENT_UP = Gauge(
    "noderings_component_up",
    "1 while this NodeRings component is serving /metrics.",
    ["component", "driver"],
)

_started = False
_lock = threading.Lock()


def _parse_addr(raw: str) -> tuple[str, int]:
    text = raw.strip()
    if not text:
        raise ValueError("metrics address is empty")
    if text.startswith("["):
        # IPv6 literal: [host]:port
        host_part, _, port_part = text[1:].partition("]:")
        if not port_part:
            raise ValueError(f"invalid metrics address {raw!r}")
        return host_part, int(port_part)
    if text.count(":") == 1:
        host, _, port_text = text.partition(":")
        return host or "0.0.0.0", int(port_text)
    # Bare port or host without port is rejected; require host:port.
    raise ValueError(f"invalid metrics address {raw!r}; expected host:port")


def start_metrics_server(*, component: str, driver: str, addr: str | None = None) -> None:
    """Start a Prometheus HTTP server once and set noderings_component_up=1.

    ``addr`` defaults to ``NODERINGS_METRICS_ADDR`` or ``0.0.0.0:9090``.
    Safe to call more than once; only the first call binds the port.
    """
    global _started
    component = component.strip()
    driver = driver.strip()
    if not component or not driver:
        raise ValueError("component and driver are required")

    resolved = (addr or os.environ.get(METRICS_ADDR_ENV) or DEFAULT_METRICS_ADDR).strip()
    host, port = _parse_addr(resolved)

    with _lock:
        if not _started:
            start_http_server(port, addr=host)
            _started = True
            _LOG.info("metrics listening on %s:%s", host, port)
        _COMPONENT_UP.labels(component=component, driver=driver).set(1)
