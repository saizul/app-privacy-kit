from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "ecommerce.yaml"


@pytest.fixture
def raw() -> dict[str, Any]:
    """A fresh copy of the example YAML as a dict, for tests to modify."""
    return copy.deepcopy(yaml.safe_load(EXAMPLE.read_text(encoding="utf-8")))


def minimal() -> dict[str, Any]:
    return {
        "app": {
            "name": "Notes",
            "developer": "Saizul Amin",
            "contact_email": "notes@saizul.com",
            "has_accounts": False,
            "postal_address": "Dhaka",
        },
        "data": [],
    }
