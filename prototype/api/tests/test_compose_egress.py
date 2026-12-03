"""T112: the compose file keeps every service local. No database, no Docker.

PS section 6 and the end-term guidelines allow no outbound call but the model provider. The browser and packet audit
(scripts/ui-egress.mjs) proves it on a running stack; these checks keep the settings that make it pass from drifting."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

COMPOSE = yaml.safe_load((Path(__file__).resolve().parents[2] / "compose.yaml").read_text(encoding="utf-8"))
SERVICES = COMPOSE["services"]


def _published(service: dict) -> list[str]:
    return [p if isinstance(p, str) else f'{p.get("host_ip", "")}:{p["published"]}:{p["target"]}'
            for p in service.get("ports", [])]


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_every_published_port_is_this_machine_only(name):
    for port in _published(SERVICES[name]):
        assert port.startswith("127.0.0.1:"), f"{name} publishes {port} on every interface"


def test_speech_services_publish_nothing():
    for name in ("voice", "speech", "tts"):
        if name in SERVICES:
            assert not SERVICES[name].get("ports"), f"{name} is reached by the api only"


def test_adminer_skips_its_version_check():
    adminer = SERVICES["adminer"]
    plugins = str(adminer.get("environment", {}).get("ADMINER_PLUGINS", "")).split()
    assert "version-noverify" in plugins, "Adminer's page otherwise calls www.adminer.org from the browser"


@pytest.mark.parametrize("name", sorted(n for n, s in SERVICES.items() if "image" in s and "build" not in s))
def test_pulled_images_are_pinned_by_digest(name):
    assert "@sha256:" in SERVICES[name]["image"], f"{name} pulls a moving tag"
