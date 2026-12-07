"""Build the three documents as a small block tree, rendered later to Markdown or HTML.

Text may contain [label](https://...) links and **bold**; everything else is literal.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model import PURPOSE_SENTENCES, PURPOSES, Config, DataItem


@dataclass
class Heading:
    level: int
    text: str


@dataclass
class Para:
    text: str


@dataclass
class Bullets:
    items: list[str]
    ordered: bool = False


@dataclass
class Table:
    header: list[str]
    rows: list[list[str]]


Block = Heading | Para | Bullets | Table


@dataclass
class Document:
    slug: str
    title: str
    blocks: list[Block] = field(default_factory=list)

    def h(self, level: int, text: str) -> None:
        self.blocks.append(Heading(level, text))

    def p(self, text: str) -> None:
        if text:
            self.blocks.append(Para(text))

    def ul(self, items: list[str], ordered: bool = False) -> None:
        if items:
            self.blocks.append(Bullets(items, ordered))

    def table(self, header: list[str], rows: list[list[str]]) -> None:
        if rows:
            self.blocks.append(Table(header, rows))


def _join(words: list[str]) -> str:
    if not words:
        return ""
    if len(words) == 1:
        return words[0]
    return ", ".join(words[:-1]) + " and " + words[-1]


def _sentence(text: str) -> str:
    """End ``text`` with exactly one full stop (unless it ends with ! or ?)."""
    text = text.rstrip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _link(label: str, url: str) -> str:
    return f"[{label}]({url})" if url else label


def _mail(email: str) -> str:
    return f"[{email}](mailto:{email})"


def _lower_label(item: DataItem) -> str:
    label = item.label
    return label if label.isupper() else label[0].lower() + label[1:]


def privacy_policy(cfg: Config) -> Document:
    app = cfg.app
    doc = Document("privacy-policy", f"{app.name} Privacy Policy")
    doc.h(1, f"{app.name} Privacy Policy")
    doc.p(f"**Effective date:** {app.effective_date}")
    who = app.developer + (f", {app.country}" if app.country else "")
    doc.p(
        f'This policy explains how {who} ("we", "us") collects, uses, shares and deletes '
        f"information when you use the {app.name} app"
        + (f" ({app.package})" if app.package else "")
        + (f" and {_link('our website', app.website)}" if app.website else "")
        + ". If you have questions, contact us at "
        + _mail(app.contact_email)
        + "."
    )

    doc.h(2, "Information we collect")
    if not cfg.data:
        doc.p("The app does not collect personal information.")
    for cat, items in cfg.items_by_category():
        doc.h(3, cat)
        lines = []
        for it in items:
            line = f"**{it.label}**" + (" (optional)" if it.optional else "")
            if it.description:
                line += f": {_sentence(it.description)}"
            if it.ephemeral:
                line += " Processed only to complete your request and not stored."
            lines.append(line)
        doc.ul(lines)

    doc.h(2, "How we use information")
    rows = []
    for key, label in PURPOSES.items():
        used = [_lower_label(d) for d in cfg.data if key in d.purposes]
        if used:
            rows.append(f"**{label}**: we use {_join(used)} {PURPOSE_SENTENCES[key]}.")
    doc.ul(rows)
    if app.sells_data:
        doc.p("We sell some personal information as described in the sharing section below.")
    else:
        doc.p("We do not sell your personal information.")

    doc.h(2, "How we share information")
    shared = [d for d in cfg.data if d.shared]
    providers = [d for d in cfg.data if any(r.service_provider for r in d.shared_with)]
    if not shared and not providers:
        doc.p("We do not share your information with third parties.")
    if shared:
        doc.p("We share the following information with third parties:")
        doc.ul(
            [
                f"**{d.label}** with "
                + _join([r.name for r in d.shared_with if not r.service_provider])
                + " for "
                + _join([PURPOSES[p].lower() for p in d.sharing_purposes])
                for d in shared
            ]
        )
    if providers:
        doc.p(
            "We use service providers that process information on our behalf and only under "
            "our instructions:"
        )
        doc.ul(
            [
                f"**{d.label}**: " + _join([r.name for r in d.shared_with if r.service_provider])
                for d in providers
            ]
        )
    doc.p(
        "We may also disclose information when the law requires it, to protect the rights and "
        "safety of our users and others, or as part of a merger or sale of the business, in "
        "which case this policy continues to apply to your information."
    )

    if cfg.third_parties:
        doc.h(2, "Third-party services")
        doc.p(
            "The app includes the following third-party services, which have their own privacy "
            "policies:"
        )
        doc.ul(
            [
                _link(t.name, t.policy_url)
                + (f": {t.purpose}" if t.purpose else "")
                + (
                    f" (receives {_join([_lower_label(DataItem(x, [])) for x in t.data])})"
                    if t.data
                    else ""
                )
                for t in cfg.third_parties
            ]
        )

    doc.h(2, "How long we keep information")
    doc.ul(
        [
            f"**{d.label}**: "
            + _sentence(d.retention or "for as long as needed for the purposes above")
            + (f" {_sentence(d.deletion)}" if d.deletion else "")
            for d in cfg.data
            if not d.ephemeral
        ]
    )

    doc.h(2, "Security")
    sec = []
    if cfg.security.encrypted_in_transit:
        sec.append("Information is encrypted in transit using HTTPS (TLS).")
    if cfg.security.encrypted_at_rest:
        sec.append("Stored information is encrypted at rest.")
    sec.extend(cfg.security.measures)
    doc.ul(sec)
    doc.p(
        "No method of transmission or storage is completely secure, but we work to protect "
        "your information and fix problems quickly."
    )

    doc.h(2, "Your choices and rights")
    rights = [
        "Access: ask us for a copy of the information we hold about you.",
        "Correction: update your details in the app or ask us to correct them.",
        "Deletion: delete your account and data as described below.",
        "Withdraw consent: turn off optional permissions (such as location or notifications) "
        "in your device settings at any time.",
    ]
    doc.ul(rights)
    doc.p(
        f"To exercise these rights, email {_mail(app.contact_email)}. We reply within "
        f"{cfg.deletion.processing_days} days."
    )

    if app.has_accounts:
        doc.h(2, "Deleting your account and data")
        how = []
        if cfg.deletion.in_app_steps:
            how.append("in the app: " + " > ".join(cfg.deletion.in_app_steps))
        if cfg.deletion.web_url:
            how.append("on the web: " + _link(cfg.deletion.web_url, cfg.deletion.web_url))
        how.append("by email: " + _mail(cfg.deletion.email))
        doc.p("You can delete your account and the associated data at any time:")
        doc.ul(how)
        doc.p(
            f"We complete deletion within {cfg.deletion.processing_days} days. Some records "
            "are kept longer where the law requires it; see the deletion page for details."
        )

    doc.h(2, "Children")
    if app.children:
        doc.p(
            f"{app.name} is designed to be used by children. We collect only the information "
            "listed above, do not use children's information for targeted advertising, and "
            "ask for parental consent where the law requires it."
        )
    else:
        doc.p(
            f"{app.name} is not directed to children under 13, and we do not knowingly collect "
            "their information. If you believe a child has given us information, contact us "
            "and we will delete it."
        )

    doc.h(2, "Changes to this policy")
    doc.p(
        "We will update the effective date above when we change this policy and tell you in the "
        "app before material changes take effect."
    )

    doc.h(2, "Contact")
    contact = [f"{app.developer}", f"Email: {_mail(app.contact_email)}"]
    if app.postal_address:
        contact.append(f"Address: {app.postal_address}")
    if app.website:
        contact.append(f"Website: {_link(app.website, app.website)}")
    doc.ul(contact)
    return doc


def deletion_page(cfg: Config) -> Document:
    app, d = cfg.app, cfg.deletion
    doc = Document("delete-account", f"Delete your {app.name} account and data")
    doc.h(1, f"Delete your {app.name} account and data")
    doc.p(
        f"This page explains how to delete your {app.name} account and the data linked to it. "
        f"{app.name} is published on Google Play by {_sentence(app.developer)}"
    )

    doc.h(2, "How to request deletion")
    if d.in_app_steps:
        doc.h(3, "In the app")
        doc.ul([*d.in_app_steps, "Confirm the request."], ordered=True)
    doc.h(3, "Without the app")
    ways = []
    if d.web_url:
        ways.append(f"Use the request form at {_link(d.web_url, d.web_url)}.")
    ways.append(
        f"Or email {_mail(d.email)} from the email address or with the phone number linked to "
        f"your account, with the subject **Delete my {app.name} account**."
    )
    doc.ul(ways)
    doc.p(
        "We may ask you to confirm the request (for example with a code sent to your phone or "
        "email) so that nobody else can delete your account."
    )

    doc.h(2, "What we delete")
    deleted = [
        f"**{x.label}**" + (f": {x.deletion}" if x.deletion else "")
        for x in cfg.data
        if not x.ephemeral and not any(r.data == x.type for r in d.retained)
    ]
    doc.ul(deleted or ["Your account and everything linked to it."])
    doc.p(
        f"Deletion is completed within **{d.processing_days} days** of the confirmed request. "
        "Backups are overwritten on their normal schedule."
    )

    if d.retained:
        doc.h(2, "What we keep, and for how long")
        doc.table(
            ["Data", "Why we keep it", "How long"],
            [[_retained_label(r.data), r.reason or "-", r.period or "-"] for r in d.retained],
        )

    if d.partial_deletion:
        doc.h(2, "Deleting some data without closing your account")
        doc.p(d.partial_deletion)

    doc.h(2, "Questions")
    doc.p(
        f"Contact {_mail(app.contact_email)}."
        + (
            f" Read the full {_link('privacy policy', app.privacy_policy_url)}."
            if app.privacy_policy_url
            else ""
        )
    )
    return doc


def _retained_label(key: str) -> str:
    from .model import DATA_TYPES

    return DATA_TYPES[key][1] if key in DATA_TYPES else key


def _yes(v: bool) -> str:
    return "Yes" if v else "No"


def data_safety(cfg: Config) -> Document:
    app = cfg.app
    doc = Document("data-safety", f"{app.name}: Google Play Data safety answers")
    doc.h(1, f"{app.name}: Google Play Data safety answers")
    doc.p(
        "Copy these answers into Play Console > Policy > App content > Data safety. They are "
        "derived from the YAML file; check them against what the app and its SDKs actually do, "
        "including libraries that collect data on their own."
    )

    doc.h(2, "Data collection and security")
    collected = list(cfg.data)
    doc.table(
        ["Question", "Answer"],
        [
            [
                "Does your app collect or share any of the required user data types?",
                _yes(bool(collected)),
            ],
            [
                "Is all of the user data collected by your app encrypted in transit?",
                _yes(cfg.security.encrypted_in_transit),
            ],
            [
                "Which of the following methods of account creation does your app support?",
                "Accounts can be created in the app"
                if app.has_accounts
                else "My app does not allow users to create an account",
            ],
            ["Delete account URL", cfg.deletion.web_url or "-"],
            [
                "Do you provide a way for users to request that some or all of their data is "
                "deleted, without requiring them to delete their account?",
                _yes(bool(cfg.deletion.partial_deletion)),
            ],
            [
                "Has your app successfully completed an independent security review?",
                _yes(cfg.security.independent_review),
            ],
        ],
    )

    doc.h(2, "Data types")
    if not collected:
        doc.p("No data types are collected or shared.")
    for cat, items in cfg.items_by_category():
        doc.h(3, cat)
        doc.table(
            [
                "Data type",
                "Collected",
                "Shared",
                "Processed ephemerally",
                "Required or optional",
                "Collection purposes",
                "Sharing purposes",
            ],
            [
                [
                    x.label,
                    "Yes",
                    _yes(x.shared),
                    _yes(x.ephemeral),
                    "Optional" if x.optional else "Required",
                    "; ".join(PURPOSES[p] for p in x.purposes),
                    "; ".join(PURPOSES[p] for p in x.sharing_purposes) or "-",
                ]
                for x in items
            ],
        )

    doc.h(2, "Notes")
    notes = [
        "Data sent to a service provider that processes it on your behalf (for example cloud "
        "hosting, or a courier that delivers your orders) is collected, not shared, in Play's "
        "terms. Mark such recipients with `service_provider: true`.",
        "Data processed only in memory and never stored can be marked as processed ephemerally.",
        "Include data collected by third-party SDKs (analytics, crash reporting, ads, payments).",
    ]
    for t in cfg.third_parties:
        if t.data:
            notes.append(f"{t.name} receives: {_join([_retained_label(x) for x in t.data])}.")
    doc.ul(notes)
    return doc


def all_documents(cfg: Config) -> list[Document]:
    docs = [privacy_policy(cfg)]
    if cfg.app.has_accounts:
        docs.append(deletion_page(cfg))
    docs.append(data_safety(cfg))
    return docs
