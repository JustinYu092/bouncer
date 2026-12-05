"""Bouncer: stop junk web responses before they reach your LLM."""

from .adapters.guard import guard
from .core import check
from .log import configure
from .rules import Rule, RuleError, load_rules, parse_rule
from .verdict import CATEGORIES, Finding, Verdict

__all__ = [
    "CATEGORIES",
    "Finding",
    "Rule",
    "RuleError",
    "Verdict",
    "check",
    "configure",
    "guard",
    "load_rules",
    "parse_rule",
]
__version__ = "0.2.2"
