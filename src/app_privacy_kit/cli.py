"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from importlib import resources
from pathlib import Path

from . import __version__
from .documents import all_documents
from .model import CATEGORY_ORDER, DATA_TYPES, PURPOSES, Config, ConfigError, load
from .render import to_html, to_markdown

EPILOG = """examples:
  app-privacy-kit init > app-privacy.yaml          start from the e-commerce example
  app-privacy-kit validate app-privacy.yaml
  app-privacy-kit build app-privacy.yaml -o site   privacy-policy, delete-account, data-safety
  app-privacy-kit build app-privacy.yaml -o site --format html
  app-privacy-kit types                            data type and purpose ids

The output is a template, not legal advice. Review it against what your app does.
"""


def example_yaml() -> str:
    return (resources.files("app_privacy_kit") / "examples" / "ecommerce.yaml").read_text(
        encoding="utf-8"
    )


def _load(path: str) -> Config | None:
    try:
        cfg = load(path)
    except ConfigError as exc:
        print(f"{path}: {len(exc.problems)} error(s)", file=sys.stderr)
        for p in exc.problems:
            print(f"  error: {p}", file=sys.stderr)
        return None
    for w in cfg.warnings:
        print(f"  warning: {w}", file=sys.stderr)
    return cfg


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="app-privacy-kit",
        description="Privacy policy, account deletion page and Google Play Data safety answers "
        "from one YAML file.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="write the documents")
    b.add_argument("config")
    b.add_argument("-o", "--out", default="privacy-site", help="output folder")
    b.add_argument("-f", "--format", choices=["md", "html", "both"], default="both")
    b.add_argument("--strict", action="store_true", help="treat warnings as errors")
    v = sub.add_parser("validate", help="check the YAML file")
    v.add_argument("config")
    v.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    sub.add_parser("init", help="print the e-commerce example YAML")
    sub.add_parser("types", help="list data types and purposes")
    args = p.parse_args(argv)

    if args.cmd == "init":
        sys.stdout.write(example_yaml())
        return 0
    if args.cmd == "types":
        print("Data types (data[].type):")
        for cat in CATEGORY_ORDER:
            print(f"  {cat}")
            for key, (c, label) in DATA_TYPES.items():
                if c == cat:
                    print(f"    {key:<24} {label}")
        print("\nPurposes (purposes / shared_with[].purposes):")
        for key, label in PURPOSES.items():
            print(f"  {key:<26} {label}")
        return 0

    cfg = _load(args.config)
    if cfg is None:
        return 1
    if args.strict and cfg.warnings:
        print("strict mode: warnings count as errors", file=sys.stderr)
        return 1
    if args.cmd == "validate":
        n, w = len(cfg.data), len(cfg.warnings)
        print(f"{args.config}: OK ({n} data types, {w} warning(s))")
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for doc in all_documents(cfg):
        if args.format in ("md", "both"):
            f = out / f"{doc.slug}.md"
            f.write_text(to_markdown(doc), encoding="utf-8")
            written.append(f)
        if args.format in ("html", "both"):
            f = out / f"{doc.slug}.html"
            f.write_text(to_html(doc), encoding="utf-8")
            written.append(f)
    for f in written:
        print(f)
    return 0
