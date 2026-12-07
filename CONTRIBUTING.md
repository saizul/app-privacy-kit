# Contributing to app-privacy-kit

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs the tests on Python 3.10, 3.11 and 3.13. Tests never touch the network.

## Wording

The generated documents are templates, not legal advice. Wording changes should make the text clearer or more accurate about what the YAML says; they should never claim something the YAML does not state. Link the source (Play Console Help page, regulation) in the PR when a change is driven by a policy.

## Data safety categories

The data types and purposes in `src/app_privacy_kit/model.py` mirror the Google Play Data safety form. If Google adds or renames one, update the table and the example.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- PyYAML is the only runtime dependency; keep it that way.

## Good first issues

- Apple App Store privacy nutrition label answer sheet
- Bangla (bn) translation of the generated documents
- Data safety CSV export matching the Play Console import format
- A GitHub Action that rebuilds the pages and fails when the YAML is invalid
- Cookie/web analytics section for web apps
