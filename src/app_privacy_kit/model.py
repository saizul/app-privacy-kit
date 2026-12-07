"""The YAML schema, Play Data safety vocabulary and validation."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# Google Play Data safety form: data type id -> (category, label).
# https://support.google.com/googleplay/android-developer/answer/10787469
DATA_TYPES: dict[str, tuple[str, str]] = {
    "approximate_location": ("Location", "Approximate location"),
    "precise_location": ("Location", "Precise location"),
    "name": ("Personal info", "Name"),
    "email": ("Personal info", "Email address"),
    "user_ids": ("Personal info", "User IDs"),
    "address": ("Personal info", "Address"),
    "phone": ("Personal info", "Phone number"),
    "race_ethnicity": ("Personal info", "Race and ethnicity"),
    "political_religious": ("Personal info", "Political or religious beliefs"),
    "sexual_orientation": ("Personal info", "Sexual orientation"),
    "other_personal": ("Personal info", "Other info"),
    "payment_info": ("Financial info", "User payment info"),
    "purchase_history": ("Financial info", "Purchase history"),
    "credit_score": ("Financial info", "Credit score"),
    "other_financial": ("Financial info", "Other financial info"),
    "health": ("Health and fitness", "Health info"),
    "fitness": ("Health and fitness", "Fitness info"),
    "emails": ("Messages", "Emails"),
    "sms_mms": ("Messages", "SMS or MMS"),
    "in_app_messages": ("Messages", "Other in-app messages"),
    "photos": ("Photos and videos", "Photos"),
    "videos": ("Photos and videos", "Videos"),
    "voice_recordings": ("Audio files", "Voice or sound recordings"),
    "music": ("Audio files", "Music files"),
    "other_audio": ("Audio files", "Other audio files"),
    "files_docs": ("Files and docs", "Files and docs"),
    "calendar": ("Calendar", "Calendar events"),
    "contacts": ("Contacts", "Contacts"),
    "app_interactions": ("App activity", "App interactions"),
    "search_history": ("App activity", "In-app search history"),
    "installed_apps": ("App activity", "Installed apps"),
    "user_generated_content": ("App activity", "Other user-generated content"),
    "other_actions": ("App activity", "Other actions"),
    "web_browsing": ("Web browsing", "Web browsing history"),
    "crash_logs": ("App info and performance", "Crash logs"),
    "diagnostics": ("App info and performance", "Diagnostics"),
    "other_performance": ("App info and performance", "Other app performance data"),
    "device_ids": ("Device or other IDs", "Device or other IDs"),
}

CATEGORY_ORDER = list(dict.fromkeys(c for c, _ in DATA_TYPES.values()))

PURPOSES: dict[str, str] = {
    "app_functionality": "App functionality",
    "analytics": "Analytics",
    "developer_communications": "Developer communications",
    "advertising": "Advertising or marketing",
    "fraud_prevention": "Fraud prevention, security, and compliance",
    "personalization": "Personalization",
    "account_management": "Account management",
}

PURPOSE_SENTENCES: dict[str, str] = {
    "app_functionality": "to provide and operate the app's features",
    "analytics": "to understand how the app is used and improve it",
    "developer_communications": "to send you service messages, such as order updates",
    "advertising": "to show or measure advertising and marketing",
    "fraud_prevention": "to prevent fraud, keep the service secure and meet legal obligations",
    "personalization": "to personalise content and recommendations",
    "account_management": "to create and manage your account",
}

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ConfigError(ValueError):
    """The YAML file cannot be used. ``problems`` lists every error found."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass
class Recipient:
    name: str
    purposes: list[str]
    service_provider: bool = False


@dataclass
class DataItem:
    type: str
    purposes: list[str]
    optional: bool = False
    shared_with: list[Recipient] = field(default_factory=list)
    ephemeral: bool = False
    retention: str = ""
    deletion: str = ""
    description: str = ""

    @property
    def category(self) -> str:
        return DATA_TYPES[self.type][0]

    @property
    def label(self) -> str:
        return DATA_TYPES[self.type][1]

    @property
    def shared(self) -> bool:
        """Shared in the Play sense: transferred to a third party that is not acting as a
        service provider on your behalf."""
        return any(not r.service_provider for r in self.shared_with)

    @property
    def sharing_purposes(self) -> list[str]:
        out: list[str] = []
        for r in self.shared_with:
            if not r.service_provider:
                out.extend(p for p in r.purposes if p not in out)
        return out


@dataclass
class ThirdParty:
    name: str
    purpose: str
    policy_url: str = ""
    data: list[str] = field(default_factory=list)


@dataclass
class Retained:
    data: str
    reason: str
    period: str


@dataclass
class Deletion:
    in_app_steps: list[str] = field(default_factory=list)
    web_url: str = ""
    email: str = ""
    processing_days: int = 30
    partial_deletion: str = ""
    retained: list[Retained] = field(default_factory=list)


@dataclass
class App:
    name: str
    developer: str
    contact_email: str
    effective_date: str
    package: str = ""
    website: str = ""
    postal_address: str = ""
    country: str = ""
    privacy_policy_url: str = ""
    has_accounts: bool = True
    children: bool = False
    sells_data: bool = False


@dataclass
class Security:
    encrypted_in_transit: bool = True
    encrypted_at_rest: bool = False
    independent_review: bool = False
    measures: list[str] = field(default_factory=list)


@dataclass
class Config:
    app: App
    data: list[DataItem]
    deletion: Deletion
    security: Security
    third_parties: list[ThirdParty]
    warnings: list[str] = field(default_factory=list)

    def items_by_category(self) -> list[tuple[str, list[DataItem]]]:
        out = []
        for cat in CATEGORY_ORDER:
            items = [d for d in self.data if d.category == cat]
            if items:
                out.append((cat, items))
        return out


def _as_list(v: Any) -> list[Any]:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def _str(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    return str(v).strip()


def parse(data: Any, source: str = "config") -> Config:
    """Validate a loaded YAML document and build a Config. Raises ConfigError with every
    problem found; non-fatal issues end up in ``Config.warnings``."""
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        raise ConfigError([f"{source}: expected a mapping at the top level"])

    a = data.get("app") or {}
    if not isinstance(a, dict):
        raise ConfigError(["`app` must be a mapping"])
    for key in ("name", "developer", "contact_email"):
        if not _str(a.get(key)):
            errors.append(f"app.{key} is required")
    email = _str(a.get("contact_email"))
    if email and not _EMAIL.match(email):
        errors.append(f"app.contact_email is not an email address: {email}")
    effective = _str(a.get("effective_date")) or dt.date.today().isoformat()
    app = App(
        name=_str(a.get("name")),
        developer=_str(a.get("developer")),
        contact_email=email,
        effective_date=effective,
        package=_str(a.get("package")),
        website=_str(a.get("website")),
        postal_address=_str(a.get("postal_address")),
        country=_str(a.get("country")),
        privacy_policy_url=_str(a.get("privacy_policy_url")),
        has_accounts=bool(a.get("has_accounts", True)),
        children=bool(a.get("children", False)),
        sells_data=bool(a.get("sells_data", False)),
    )
    if not app.postal_address:
        warnings.append("app.postal_address is empty; many laws expect a physical address")

    items: list[DataItem] = []
    seen: set[str] = set()
    for i, raw in enumerate(_as_list(data.get("data"))):
        where = f"data[{i}]"
        if not isinstance(raw, dict):
            errors.append(f"{where} must be a mapping")
            continue
        t = _str(raw.get("type"))
        where = f"data[{i}] ({t or '?'})"
        if t not in DATA_TYPES:
            errors.append(f"{where}: unknown type; run `app-privacy-kit types` for the list")
            continue
        if t in seen:
            errors.append(f"{where}: listed twice")
        seen.add(t)
        purposes = [_str(p) for p in _as_list(raw.get("purposes"))]
        bad = [p for p in purposes if p not in PURPOSES]
        if bad:
            errors.append(f"{where}: unknown purpose(s) {', '.join(bad)}")
        if not purposes:
            errors.append(f"{where}: at least one purpose is required")
        recipients: list[Recipient] = []
        for j, r in enumerate(_as_list(raw.get("shared_with"))):
            if isinstance(r, str):
                r = {"name": r}
            if not isinstance(r, dict) or not _str(r.get("name")):
                errors.append(f"{where}: shared_with[{j}] needs a name")
                continue
            rp = [_str(p) for p in _as_list(r.get("purposes"))] or purposes
            badp = [p for p in rp if p not in PURPOSES]
            if badp:
                errors.append(f"{where}: shared_with[{j}] unknown purpose(s) {', '.join(badp)}")
            recipients.append(
                Recipient(_str(r["name"]), rp, bool(r.get("service_provider", False)))
            )
        if raw.get("shared") is True and not recipients:
            errors.append(f"{where}: shared is true but shared_with is empty")
        item = DataItem(
            type=t,
            purposes=[p for p in purposes if p in PURPOSES],
            optional=bool(raw.get("optional", False)),
            shared_with=recipients,
            ephemeral=bool(raw.get("ephemeral", False)),
            retention=_str(raw.get("retention")),
            deletion=_str(raw.get("deletion")),
            description=_str(raw.get("description")),
        )
        if not item.retention and not item.ephemeral:
            warnings.append(
                f"{where}: no retention period; the policy will say it is kept "
                "for as long as needed"
            )
        if "advertising" in item.purposes and t in ("health", "fitness"):
            warnings.append(f"{where}: health data used for advertising is restricted by Play")
        items.append(item)
    if not items:
        warnings.append("no data types listed: the Data safety sheet will say no data is collected")

    d = data.get("deletion") or {}
    if not isinstance(d, dict):
        errors.append("`deletion` must be a mapping")
        d = {}
    retained = []
    for j, r in enumerate(_as_list(d.get("retained"))):
        if not isinstance(r, dict) or not _str(r.get("data")):
            errors.append(f"deletion.retained[{j}] needs data, reason and period")
            continue
        retained.append(Retained(_str(r["data"]), _str(r.get("reason")), _str(r.get("period"))))
    try:
        days = int(d.get("processing_days", 30))
    except (TypeError, ValueError):
        errors.append("deletion.processing_days must be a number")
        days = 30
    deletion = Deletion(
        in_app_steps=[_str(s) for s in _as_list(d.get("in_app_steps"))],
        web_url=_str(d.get("web_url")),
        email=_str(d.get("email")) or app.contact_email,
        processing_days=days,
        partial_deletion=_str(d.get("partial_deletion")),
        retained=retained,
    )
    if app.has_accounts:
        if not deletion.web_url:
            errors.append(
                "deletion.web_url is required when app.has_accounts is true: Google Play needs "
                "a web page where users can request account deletion without the app"
            )
        elif not deletion.web_url.startswith("https://"):
            errors.append("deletion.web_url must be an https:// URL")
        if not deletion.in_app_steps:
            warnings.append(
                "deletion.in_app_steps is empty; Play also expects deletion from inside the app"
            )

    s = data.get("security") or {}
    security = Security(
        encrypted_in_transit=bool(s.get("encrypted_in_transit", True)),
        encrypted_at_rest=bool(s.get("encrypted_at_rest", False)),
        independent_review=bool(s.get("independent_review", False)),
        measures=[_str(m) for m in _as_list(s.get("measures"))],
    )
    if not security.encrypted_in_transit:
        warnings.append(
            "security.encrypted_in_transit is false; the Data safety section will "
            "show that data is not encrypted in transit"
        )

    tps = []
    for j, t in enumerate(_as_list(data.get("third_parties"))):
        if not isinstance(t, dict) or not _str(t.get("name")):
            errors.append(f"third_parties[{j}] needs a name")
            continue
        unknown = [x for x in _as_list(t.get("data")) if _str(x) not in DATA_TYPES]
        if unknown:
            errors.append(
                f"third_parties[{j}] ({t['name']}): unknown data type(s) "
                f"{', '.join(map(str, unknown))}"
            )
        not_listed = [
            _str(x)
            for x in _as_list(t.get("data"))
            if _str(x) in DATA_TYPES and _str(x) not in seen
        ]
        if not_listed:
            warnings.append(
                f"third_parties[{j}] ({t['name']}) receives "
                f"{', '.join(not_listed)}, which is not listed under data"
            )
        tps.append(
            ThirdParty(
                _str(t["name"]),
                _str(t.get("purpose")),
                _str(t.get("policy_url")),
                [_str(x) for x in _as_list(t.get("data"))],
            )
        )

    if app.children:
        warnings.append(
            "app.children is true: check the Google Play Families Policy and your "
            "local child-privacy law; this tool does not cover them in depth"
        )
    if errors:
        raise ConfigError(errors)
    return Config(app, items, deletion, security, tps, warnings)


def load(path: str | Path) -> Config:
    p = Path(path)
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError([f"cannot read {p}: {exc}"]) from exc
    except yaml.YAMLError as exc:
        raise ConfigError([f"{p}: invalid YAML: {exc}"]) from exc
    return parse(data, str(p))
