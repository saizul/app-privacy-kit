from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import EXAMPLE

from app_privacy_kit import parse, privacy_policy, to_html, to_markdown
from app_privacy_kit.cli import example_yaml, main
from app_privacy_kit.render import inline


def test_inline_links_bold_code() -> None:
    assert inline("see [docs](https://x.io/a?b=1&c=2)") == (
        'see <a href="https://x.io/a?b=1&amp;c=2">docs</a>'
    )
    assert inline("**bold** and `code`") == "<strong>bold</strong> and <code>code</code>"
    assert inline("[mail](mailto:a@b.io)") == '<a href="mailto:a@b.io">mail</a>'


def test_inline_blocks_unsafe_links_and_html() -> None:
    assert "<a" not in inline("[x](javascript:alert(1))")
    assert inline("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    # a quote in the URL stays escaped, so it cannot close the href attribute
    assert '"onmouseover' not in inline('[x](https://x.io/"onmouseover=1)')


def test_html_escapes_yaml_values(raw: dict[str, Any]) -> None:
    raw["app"]["name"] = 'Evil <img src=x onerror="alert(1)">'
    html = to_html(privacy_policy(parse(raw)))
    assert "<img" not in html
    assert "&lt;img" in html
    assert "Content-Security-Policy" in html
    assert html.startswith("<!DOCTYPE html>")


def test_markdown_table_escapes_pipes(raw: dict[str, Any]) -> None:
    from app_privacy_kit import deletion_page

    raw["deletion"]["retained"][0]["reason"] = "tax | accounting"
    assert "tax \\| accounting" in to_markdown(deletion_page(parse(raw)))


def test_init_matches_repo_example() -> None:
    assert example_yaml() == EXAMPLE.read_text(encoding="utf-8")


def test_cli_build(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", str(EXAMPLE), "-o", str(tmp_path)]) == 0
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == [
        "data-safety.html",
        "data-safety.md",
        "delete-account.html",
        "delete-account.md",
        "privacy-policy.html",
        "privacy-policy.md",
    ]
    assert main(["build", str(EXAMPLE), "-o", str(tmp_path / "h"), "-f", "html"]) == 0
    assert all(p.suffix == ".html" for p in (tmp_path / "h").iterdir())


def test_cli_validate_and_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["validate", str(EXAMPLE)]) == 0
    assert "OK (11 data types" in capsys.readouterr().out
    bad = yaml.safe_load(EXAMPLE.read_text())
    bad["data"][0]["type"] = "dna"
    bad["deletion"].pop("in_app_steps")
    f = tmp_path / "bad.yaml"
    f.write_text(yaml.safe_dump(bad))
    assert main(["validate", str(f)]) == 1
    assert "unknown type" in capsys.readouterr().err
    bad["data"][0]["type"] = "name"
    f.write_text(yaml.safe_dump(bad))
    assert main(["validate", str(f)]) == 0
    assert main(["validate", str(f), "--strict"]) == 1


def test_cli_init_and_types(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["init"]) == 0
    assert "ShopNest" in capsys.readouterr().out
    assert main(["types"]) == 0
    out = capsys.readouterr().out
    assert "precise_location" in out and "fraud_prevention" in out
