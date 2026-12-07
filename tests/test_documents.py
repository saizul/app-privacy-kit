from __future__ import annotations

from typing import Any

from conftest import EXAMPLE, ROOT, minimal

from app_privacy_kit import (
    all_documents,
    data_safety,
    deletion_page,
    load,
    parse,
    privacy_policy,
    to_html,
    to_markdown,
)


def md(doc: Any) -> str:
    return to_markdown(doc)


def test_example_output_is_up_to_date() -> None:
    """examples/output is committed; regenerate it with
    `app-privacy-kit build examples/ecommerce.yaml -o examples/output`."""
    for doc in all_documents(load(EXAMPLE)):
        out = ROOT / "examples" / "output"
        assert (out / f"{doc.slug}.md").read_text(encoding="utf-8") == to_markdown(doc)
        assert (out / f"{doc.slug}.html").read_text(encoding="utf-8") == to_html(doc)


def test_policy_sections() -> None:
    text = md(privacy_policy(load(EXAMPLE)))
    for heading in (
        "# ShopNest Privacy Policy",
        "## Information we collect",
        "## How we use information",
        "## How we share information",
        "## Third-party services",
        "## How long we keep information",
        "## Security",
        "## Your choices and rights",
        "## Deleting your account and data",
        "## Children",
        "## Contact",
    ):
        assert heading in text
    assert "**Email address** (optional): For receipts and order updates." in text
    assert "We do not sell your personal information." in text
    assert "- **Phone number**: our delivery partners (couriers) and our SMS gateway" in text
    assert "in the app: Open the Account tab > Tap Settings > Tap Delete account" in text
    assert "Processed only to complete your request and not stored." in text
    assert ".." not in text


def test_policy_without_data_or_accounts() -> None:
    text = md(privacy_policy(parse(minimal())))
    assert "The app does not collect personal information." in text
    assert "We do not share your information with third parties." in text
    assert "Deleting your account" not in text
    assert [d.slug for d in all_documents(parse(minimal()))] == ["privacy-policy", "data-safety"]


def test_policy_mentions_real_sharing(raw: dict[str, Any]) -> None:
    raw["data"][0]["shared_with"] = [{"name": "AdCo", "purposes": ["advertising"]}]
    raw["app"]["sells_data"] = True
    text = md(privacy_policy(parse(raw)))
    assert "**Name** with AdCo for advertising or marketing" in text
    assert "We sell some personal information" in text


def test_children_wording(raw: dict[str, Any]) -> None:
    raw["app"]["children"] = True
    assert "designed to be used by children" in md(privacy_policy(parse(raw)))


def test_deletion_page() -> None:
    text = md(deletion_page(load(EXAMPLE)))
    assert "1. Open the Account tab" in text and "4. Confirm the request." in text
    assert "https://shopnest.example.com/delete-account" in text
    assert "| Purchase history | Tax and accounting law requires us to keep invoices." in text
    assert "| Records of fraud or abuse |" in text
    # retained data is not listed under "What we delete"
    deleted = text.split("## What we delete")[1].split("##")[0]
    assert "Purchase history" not in deleted
    assert "User payment info" not in deleted  # ephemeral, never stored
    assert "within **30 days**" in text


def test_data_safety_sheet() -> None:
    text = md(data_safety(load(EXAMPLE)))
    assert "| Is all of the user data collected by your app encrypted in transit? | Yes |" in text
    assert "| Delete account URL | https://shopnest.example.com/delete-account |" in text
    assert "| User payment info | Yes | No | Yes | Optional | App functionality | - |" in text
    assert "| Phone number | Yes | No | No | Required |" in text
    assert "Firebase Cloud Messaging receives: Device or other IDs." in text


def test_data_safety_shared_and_no_data(raw: dict[str, Any]) -> None:
    raw["data"][0]["shared_with"] = [{"name": "AdCo", "purposes": ["advertising"]}]
    text = md(data_safety(parse(raw)))
    assert (
        "| Name | Yes | Yes | No | Required | App functionality; Account management | "
        "Advertising or marketing |" in text
    )
    empty = md(data_safety(parse(minimal())))
    assert "| Does your app collect or share any of the required user data types? | No |" in empty
    assert "No data types are collected or shared." in empty
