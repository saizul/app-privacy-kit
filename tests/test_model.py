from __future__ import annotations

from typing import Any

import pytest
from conftest import EXAMPLE, minimal

from app_privacy_kit import DATA_TYPES, PURPOSES, ConfigError, load, parse


def test_example_loads_cleanly() -> None:
    cfg = load(EXAMPLE)
    assert cfg.warnings == []
    assert cfg.app.name == "ShopNest"
    assert cfg.app.effective_date == "2026-12-07"  # YAML date becomes ISO text
    assert len(cfg.data) == 11
    assert cfg.deletion.web_url.endswith("/delete-account")
    assert [r.period for r in cfg.deletion.retained] == ["6 years after the order", "2 years"]


def test_service_providers_are_not_sharing() -> None:
    cfg = load(EXAMPLE)
    phone = next(d for d in cfg.data if d.type == "phone")
    assert phone.shared_with and not phone.shared
    assert phone.sharing_purposes == []


def test_real_sharing(raw: dict[str, Any]) -> None:
    raw["data"][0]["shared_with"] = [
        {"name": "Ad network", "purposes": ["advertising"]},
        {"name": "Courier", "service_provider": True},
    ]
    item = parse(raw).data[0]
    assert item.shared
    assert item.sharing_purposes == ["advertising"]


def test_vocabulary_matches_play_form() -> None:
    cats = {c for c, _ in DATA_TYPES.values()}
    assert len(cats) == 14
    assert len(DATA_TYPES) == 38
    assert set(PURPOSES) == {
        "app_functionality", "analytics", "developer_communications", "advertising",
        "fraud_prevention", "personalization", "account_management",
    }  # fmt: skip


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r["app"].pop("name"), "app.name is required"),
        (lambda r: r["app"].update(contact_email="nope"), "not an email"),
        (lambda r: r["data"][0].update(type="dna"), "unknown type"),
        (lambda r: r["data"][0].update(purposes=["world_domination"]), "unknown purpose"),
        (lambda r: r["data"][0].update(purposes=[]), "at least one purpose"),
        (lambda r: r["data"].append(dict(r["data"][0])), "listed twice"),
        (lambda r: r["data"][2].update(shared=True), "shared_with is empty"),
        (lambda r: r["deletion"].pop("web_url"), "deletion.web_url is required"),
        (lambda r: r["deletion"].update(web_url="http://x.io/d"), "https://"),
        (lambda r: r["third_parties"][0].update(data=["dna"]), "unknown data type"),
        (lambda r: r["deletion"].update(processing_days="soon"), "processing_days"),
    ],
)
def test_errors(raw: dict[str, Any], mutate: Any, message: str) -> None:
    mutate(raw)
    with pytest.raises(ConfigError) as e:
        parse(raw)
    assert any(message in p for p in e.value.problems), e.value.problems


def test_all_errors_reported_together(raw: dict[str, Any]) -> None:
    raw["app"].pop("name")
    raw["data"][0]["type"] = "dna"
    with pytest.raises(ConfigError) as e:
        parse(raw)
    assert len(e.value.problems) == 2


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r["data"][0].pop("retention"), "no retention period"),
        (lambda r: r["deletion"].pop("in_app_steps"), "in_app_steps is empty"),
        (lambda r: r["app"].update(children=True), "Families Policy"),
        (lambda r: r["security"].update(encrypted_in_transit=False), "not encrypted"),
        (lambda r: r["third_parties"][0].update(data=["contacts"]), "not listed under data"),
        (lambda r: r["app"].pop("postal_address"), "postal_address"),
    ],
)
def test_warnings(raw: dict[str, Any], mutate: Any, message: str) -> None:
    mutate(raw)
    assert any(message in w for w in parse(raw).warnings)


def test_minimal_app_without_accounts() -> None:
    cfg = parse(minimal())
    assert cfg.app.has_accounts is False
    assert any("no data types" in w for w in cfg.warnings)


def test_bad_top_level_and_yaml(tmp_path) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ConfigError):
        parse(["not", "a", "mapping"])
    f = tmp_path / "bad.yaml"
    f.write_text("app: [unclosed")
    with pytest.raises(ConfigError, match="invalid YAML"):
        load(f)
    with pytest.raises(ConfigError, match="cannot read"):
        load(tmp_path / "missing.yaml")
