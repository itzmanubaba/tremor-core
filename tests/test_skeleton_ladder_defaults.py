"""fix (4): the default app ladders use working Crusoe tiers (no retired gpu-small), and gpu-h200 is tried first
when $MODAL_QWEN_URL is set. Offline: only the resolved tier names are checked, no model is called."""
import tomllib

import pytest

from skeleton.apps.coder.coder import CONFIG as CODER_TOML
from skeleton.apps.helpdesk.helpdesk import CONFIG as HELPDESK_TOML
from skeleton.apps.store.store import CONFIG as STORE_TOML
from skeleton.core import Assistant, Config


@pytest.mark.parametrize("toml_path", [CODER_TOML, HELPDESK_TOML, STORE_TOML])
def test_toml_default_ladder_has_no_retired_gpu_small(toml_path):
    ladder = tomllib.loads(toml_path.read_text())["ladder"]
    assert "gpu-small" not in ladder  # the self-hosted V100 30B is retired
    assert ladder == ["crusoe-small", "cloud-deepseek"]


def test_config_default_ladder():
    assert Config().ladder == ["crusoe-small", "cloud-deepseek"]


def test_default_ladder_resolves_without_a_gpu():
    # demo mode resolves tiers from chimera.example.toml; every default-ladder name must exist there
    assert Assistant({"namespace": "ladder"}).ladder == ["crusoe-small", "cloud-deepseek"]


def test_gpu_h200_is_tried_first_when_its_url_is_set(monkeypatch):
    monkeypatch.setenv("MODAL_QWEN_URL", "http://example.invalid")
    assert Assistant({"namespace": "h200"}).ladder == ["gpu-h200", "crusoe-small", "cloud-deepseek"]


def test_gpu_h200_is_absent_without_its_url(monkeypatch):
    monkeypatch.delenv("MODAL_QWEN_URL", raising=False)
    assert "gpu-h200" not in Assistant({"namespace": "noh200"}).ladder
