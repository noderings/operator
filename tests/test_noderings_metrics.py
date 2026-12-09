"""Tests for the shared noderings_metrics helper."""

from __future__ import annotations

import socket
import urllib.request

import pytest
from prometheus_client import REGISTRY

from noderings_metrics import start_metrics_server


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_start_metrics_server_exposes_component_up() -> None:
    port = _free_port()
    start_metrics_server(component="operator", driver="proxmox", addr=f"127.0.0.1:{port}")

    with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2) as resp:
        body = resp.read().decode("utf-8")

    assert "noderings_component_up" in body
    assert 'component="operator"' in body
    assert 'driver="proxmox"' in body

    samples = [
        sample
        for metric in REGISTRY.collect()
        if metric.name == "noderings_component_up"
        for sample in metric.samples
        if sample.name == "noderings_component_up"
    ]
    match = [
        s
        for s in samples
        if s.labels.get("component") == "operator" and s.labels.get("driver") == "proxmox"
    ]
    assert match
    assert match[0].value == 1.0


def test_start_metrics_server_requires_labels() -> None:
    with pytest.raises(ValueError, match="component and driver"):
        start_metrics_server(component="", driver="proxmox", addr="127.0.0.1:1")
