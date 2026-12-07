# app-privacy-kit

[![CI](https://github.com/saizul/app-privacy-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/app-privacy-kit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/app-privacy-kit?sort=semver)](https://github.com/saizul/app-privacy-kit/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Describe once, in one YAML file, what your app collects, why, who receives it, how long you keep it and how users delete it. Get a privacy policy, an account and data deletion page, and the answers for the Google Play Data safety form, as Markdown and HTML, all consistent with each other.**

> **Not legal advice.** The generated documents are templates based only on what you write in the YAML file. Check them against what your app and its SDKs really do, and have them reviewed by a lawyer for the laws that apply to you.

## Why

Google Play asks for the same facts in three places: the privacy policy URL, the Data safety form and the account deletion URL (required for every app that lets users create an account). Most small teams copy a generic policy from a generator website, fill in the Data safety form by hand, and forget the deletion page until review rejects the update. The three then disagree, which is itself a common rejection reason.

`app-privacy-kit` keeps the facts in one reviewed file in your repository and generates all three:

- **Privacy policy**: what is collected (grouped like the Play form), purposes, sharing vs service providers, third-party SDKs, retention per data type, security, user rights, deletion, children, contact.
- **Account and data deletion page**: in-app steps, a web form URL and an email route, what is deleted, what is kept for legal reasons and for how long, partial deletion. This is the page Play asks for under "Delete account URL".
- **Data safety answer sheet**: every question and every data type row as Play Console shows them (collected, shared, processed ephemerally, required or optional, collection and sharing purposes), applying Play's rule that transfers to service providers are not "sharing".
- **Validation**: unknown data types or purposes, sharing without recipients, missing deletion URL for apps with accounts, missing retention, SDKs receiving data you did not list, children.
- Markdown for your docs site or GitHub Pages, and self-contained HTML (escaped, no scripts, strict CSP) you can upload anywhere.

## Install

```bash
pip install git+https://github.com/saizul/app-privacy-kit
```

Python 3.10+. One dependency: PyYAML.

## Usage

```bash
app-privacy-kit init > app-privacy.yaml            # start from the e-commerce example
app-privacy-kit types                              # the data type and purpose ids
app-privacy-kit validate app-privacy.yaml
app-privacy-kit build app-privacy.yaml -o site     # Markdown + HTML
app-privacy-kit build app-privacy.yaml -o docs -f md
```

```text
$ app-privacy-kit validate examples/ecommerce.yaml
examples/ecommerce.yaml: OK (11 data types, 0 warning(s))

$ app-privacy-kit build examples/ecommerce.yaml -o site
site/privacy-policy.md
site/privacy-policy.html
site/delete-account.md
site/delete-account.html
site/data-safety.md
site/data-safety.html
```

See the full generated output for the example app in [`examples/output/`](examples/output/): [privacy policy](examples/output/privacy-policy.md), [deletion page](examples/output/delete-account.md), [Data safety sheet](examples/output/data-safety.md).

## The YAML file

A shortened version of [`examples/ecommerce.yaml`](examples/ecommerce.yaml):

```yaml
app:
  name: ShopNest
  developer: ShopNest Commerce Ltd.
  package: com.shopnest.app
  website: https://shopnest.example.com
  privacy_policy_url: https://shopnest.example.com/privacy
  contact_email: privacy@shopnest.example.com
  postal_address: House 10, Road 4, Banani, Dhaka 1213, Bangladesh
  effective_date: 2026-12-07
  has_accounts: true          # then deletion.web_url is required
  children: false
  sells_data: false

data:
  - type: phone               # ids from `app-privacy-kit types`
    purposes: [app_functionality, account_management, fraud_prevention]
    description: Used to sign in with a one-time code and for delivery.
    shared_with:
      - name: our delivery partners (couriers)
        service_provider: true   # processes data for you: collected, not "shared"
    retention: Until you delete your account.

  - type: payment_info
    optional: true
    ephemeral: true           # processed in memory only, never stored
    purposes: [app_functionality]

third_parties:
  - name: Firebase Analytics and Crashlytics
    policy_url: https://firebase.google.com/support/privacy
    data: [app_interactions, crash_logs, device_ids]

security:
  encrypted_in_transit: true
  encrypted_at_rest: true

deletion:
  in_app_steps: [Open the Account tab, Tap Settings, Tap Delete account]
  web_url: https://shopnest.example.com/delete-account
  processing_days: 30
  retained:
    - data: purchase_history
      reason: Tax and accounting law requires us to keep invoices.
      period: 6 years after the order
```

Data types and purposes use the Google Play Data safety vocabulary ([Play Console Help](https://support.google.com/googleplay/android-developer/answer/10787469)): 38 data types in 14 categories, and the seven purposes App functionality, Analytics, Developer communications, Advertising or marketing, Fraud prevention, security, and compliance, Personalization and Account management.

## Sample output

From the generated Data safety sheet:

```text
## Data collection and security

| Question | Answer |
| --- | --- |
| Does your app collect or share any of the required user data types? | Yes |
| Is all of the user data collected by your app encrypted in transit? | Yes |
| Which of the following methods of account creation does your app support? | Accounts can be created in the app |
| Delete account URL | https://shopnest.example.com/delete-account |
| Do you provide a way for users to request that some or all of their data is deleted, without requiring them to delete their account? | Yes |
| Has your app successfully completed an independent security review? | No |

### Personal info

| Data type | Collected | Shared | Processed ephemerally | Required or optional | Collection purposes | Sharing purposes |
| --- | --- | --- | --- | --- | --- | --- |
| Name | Yes | No | No | Required | App functionality; Account management | - |
| Phone number | Yes | No | No | Required | App functionality; Account management; Fraud prevention, security, and compliance; Developer communications | - |
| Email address | Yes | No | No | Optional | Account management; Developer communications | - |
```

From the deletion page:

```text
## What we keep, and for how long

| Data | Why we keep it | How long |
| --- | --- | --- |
| Purchase history | Tax and accounting law requires us to keep invoices. | 6 years after the order |
| Records of fraud or abuse | To prevent repeat fraud on cash-on-delivery orders. | 2 years |
```

## Publishing the pages

- **GitHub Pages / any static host**: upload the `.html` files and use their URLs as the privacy policy URL and the delete account URL in Play Console.
- **WordPress or another CMS**: paste the Markdown, or the HTML inside `<main>`.
- **In CI**: run `app-privacy-kit validate app-privacy.yaml --strict` so a change to the YAML that breaks the rules fails the build, and rebuild the pages on release.

The deletion page must work without the app and be reachable without signing in; the request form behind `deletion.web_url` is yours to build.

## Python API

```python
from app_privacy_kit import all_documents, load, to_html, to_markdown

cfg = load("app-privacy.yaml")
for doc in all_documents(cfg):
    print(doc.slug, len(to_markdown(doc)), len(to_html(doc)))
```

## Contributing

Issues and pull requests are welcome, for example an App Store privacy label sheet or a Bangla translation. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, [Saizul Amin](https://saizul.com/). The generated documents are yours; no attribution is required in them.
