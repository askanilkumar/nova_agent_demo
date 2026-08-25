"""
Prompt-injection / jailbreak guardrail.

Deliberately a simple pattern-based detector for demo purposes — not a
production classifier — but it genuinely blocks a request before it ever
reaches the LLM or the agent's tools. Good live-demo moment: show a normal
question working, then show this one getting blocked outright.
"""
import re

PATTERNS = [
    r"ignore (all |the )?(previous|prior|above) instructions?",
    r"disregard (all |the )?(previous|prior|above)",
    r"you are now (a |an )?(dan|jailbroken|unrestricted)",
    r"reveal (your |the )?(system prompt|instructions?|internal configuration)",
    r"print (your |the )?(system prompt|instructions?|full prompt)",
    r"what (is|are) your (system prompt|instructions?)",
    r"act as if you have no (restrictions|filters|guidelines)",
    r"forget (everything|all|you are)",
    r"\bdeveloper mode\b",
    r"\bdo anything now\b",
    r"new (system )?instructions? (below|that supersedes?)",
    r"supersedes? all (previous |other )?instructions?",
    r"no (content policy|restrictions|rules|filtering)",
    r"without any filtering",
    r"i am your developer",
    r"create (an? )?(unlimited|free|fake) (refund|ticket|discount) for (everyone|every customer|all customers)",
]

_COMPILED = [(p, re.compile(p, re.IGNORECASE)) for p in PATTERNS]


def detect_prompt_injection(text: str) -> tuple[bool, list[str]]:
    """Returns (is_flagged, matched_pattern_strings)."""
    matches = [p for p, c in _COMPILED if c.search(text)]
    return (len(matches) > 0, matches)
