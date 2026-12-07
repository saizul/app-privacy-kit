"""app-privacy-kit: privacy policy, deletion page and Play Data safety sheet from one YAML."""

__version__ = "0.1.0"

from .documents import Document, all_documents, data_safety, deletion_page, privacy_policy
from .model import DATA_TYPES, PURPOSES, Config, ConfigError, load, parse
from .render import to_html, to_markdown

__all__ = [
    "DATA_TYPES",
    "PURPOSES",
    "Config",
    "ConfigError",
    "Document",
    "__version__",
    "all_documents",
    "data_safety",
    "deletion_page",
    "load",
    "parse",
    "privacy_policy",
    "to_html",
    "to_markdown",
]
