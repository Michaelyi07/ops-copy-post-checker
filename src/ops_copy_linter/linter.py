# -*- coding: utf-8 -*-
"""OpsCopyLinter — operational copy post-checker (pure function).

Pure function OpsCopyLinter.check(channel, content_json) -> list[LintIssue].
All thresholds and rule parameters are read from config/ops/lint_rules.yaml
and forbidden_words.txt at call time — no thresholds are hardcoded here.
The checker never modifies its input and never sends anything anywhere.

Integration point (documented per ticket): the review queue calls
``OpsCopyLinter().check(channel, content_json)`` next to the draft and
renders the returned LintIssue list. The queue page itself is a separate
ticket and is out of scope here.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

RULES_PATH_ENV = "OPS_COPY_LINTER_RULES"
FORBIDDEN_WORDS_PATH_ENV = "OPS_COPY_LINTER_FORBIDDEN_WORDS"

# Codes issued by the six rule categories.
CODE_SUPERLATIVE = "SUPERLATIVE_WORD"
CODE_CHANNEL_LIMIT = "CHANNEL_LIMIT_EXCEEDED"
CODE_TAG_LIMIT = "TOPIC_TAG_LIMIT_EXCEEDED"
CODE_PLACEHOLDER = "RESIDUAL_PLACEHOLDER"
CODE_FABRICATED_NUMBER = "FABRICATED_NUMBER"
CODE_EMOJI_LIMIT = "EMOJI_LIMIT_EXCEEDED"
CODE_URL = "URL_NOT_ALLOWED"

_NUMBER_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?")
_BRACKET_PLACEHOLDER_RE = re.compile(r"\[\[[A-Za-z0-9_]+\]\]")
_VARIABLE_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
# URL: explicit scheme / www prefix / bare dotted domain (optionally with path)
_URL_RE = re.compile(
    r"https?://\S+"
    r"|www\.[^\s]+"
    r"|(?:[A-Za-z0-9][A-Za-z0-9-]*\.)+[A-Za-z]{2,}(?:/\S*)?",
    re.IGNORECASE,
)
# one emoji sequence = base emoji codepoint optionally joined by ZWJ
_EMOJI_SEQ_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]"
    "(?:\u200D[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF])*"
)


@dataclass(frozen=True)
class LintIssue:
    """One lint finding. Fields are exactly ``code, severity, path, message``."""

    code: str
    severity: str  # "error" or "warn"
    path: str  # dotted path of the offending field, e.g. "title", "topic_tags[2]"
    message: str


def _iter_text_fields(content_json: Any) -> list[tuple[str, str]]:
    """Yield (path, text) for every string value reachable in content_json.

    Dict values are keyed by their key; list values by ``key[index]``.
    """
    out: list[tuple[str, str]] = []

    def walk(node: Any, prefix: str) -> None:
        if isinstance(node, str):
            out.append((prefix, node))
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{prefix}.{k}" if prefix else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{prefix}[{i}]")

    walk(content_json, "")
    return out


def _match_word(word: str, text: str) -> bool:
    """Substring match for CJK words; ASCII words must not be flanked by
    ASCII alphanumerics (word boundary), while CJK neighbors still count as
    boundaries ("这是best的选择" hits "best", "bestseller" does not)."""
    if word.isascii():
        return (
            re.search(
                rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])",
                text,
                re.IGNORECASE,
            )
            is not None
        )
    return word in text


class OpsCopyLinter:
    """Config-driven linter. Pure: reads input, returns issues, mutates nothing."""

    def __init__(
        self,
        rules_path: str | Path | None = None,
        forbidden_words_path: str | Path | None = None,
    ) -> None:
        pkg_root = Path(__file__).resolve().parent.parent.parent
        default_rules = pkg_root / "config" / "ops" / "lint_rules.yaml"
        self.rules_path = Path(
            rules_path
            or os.environ.get(RULES_PATH_ENV)
            or default_rules
        )
        self.forbidden_words_path = Path(
            forbidden_words_path
            or os.environ.get(FORBIDDEN_WORDS_PATH_ENV)
            or self.rules_path.parent / "forbidden_words.txt"
        )

    # -- config loading (read at every check() call: config edits take
    #    effect immediately with zero code changes) -------------------------

    def _load_rules(self) -> dict:
        with open(self.rules_path, "r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        if not isinstance(cfg, dict) or "channels" not in cfg or "rules" not in cfg:
            raise ValueError(f"invalid lint rules file: {self.rules_path}")
        return cfg

    def _load_forbidden_words(self) -> list[str]:
        words: list[str] = []
        with open(self.forbidden_words_path, "r", encoding="utf-8") as fh:
            for line in fh:
                w = line.strip()
                if w and not w.startswith("#"):
                    words.append(w)
        return words

    # -- public API --------------------------------------------------------

    def check(self, channel: str, content_json: dict) -> list[LintIssue]:
        """Lint one piece of operational copy for ``channel``.

        Returns a list of LintIssue (possibly empty). Does not modify
        ``content_json`` and performs no I/O besides reading the config
        files. The config is re-read on every call.
        """
        cfg = self._load_rules()
        rules = cfg.get("rules", {})
        channel_cfg = (cfg.get("channels") or {}).get(channel)
        issues: list[LintIssue] = []

        field_texts = _iter_text_fields(content_json)
        sev = lambda rule_key, fallback: rules.get(rule_key, {}).get(
            "severity", fallback
        )

        if rules.get("superlative_words", {}).get("enabled", True):
            issues += self._check_superlative(
                self._load_forbidden_words(), field_texts,
                sev("superlative_words", "error"),
            )
        if channel_cfg is not None:
            if rules.get("channel_limits", {}).get("enabled", True):
                issues += self._check_channel_limits(
                    channel_cfg, content_json, sev("channel_limits", "error")
                )
            if rules.get("fabricated_numbers", {}).get("enabled", True):
                issues += self._check_fabricated_numbers(
                    channel_cfg, content_json, field_texts,
                    sev("fabricated_numbers", "warn"),
                )
        if rules.get("residual_placeholders", {}).get("enabled", True):
            issues += self._check_placeholders(
                rules["residual_placeholders"], field_texts,
                sev("residual_placeholders", "error"),
            )
        if rules.get("emoji", {}).get("enabled", True):
            issues += self._check_emoji(
                rules["emoji"], field_texts, sev("emoji", "warn")
            )
        if rules.get("url_present", {}).get("enabled", True):
            issues += self._check_urls(field_texts, sev("url_present", "error"))

        return issues

    # -- rule implementations ---------------------------------------------

    def _check_superlative(
        self,
        words: list[str],
        field_texts: list[tuple[str, str]],
        severity: str,
    ) -> list[LintIssue]:
        issues: list[LintIssue] = []
        for path, text in field_texts:
            for word in words:
                if _match_word(word, text):
                    issues.append(
                        LintIssue(
                            code=CODE_SUPERLATIVE,
                            severity=severity,
                            path=path,
                            message=f"advertising-law superlative word hit: {word!r}",
                        )
                    )
        return issues

    def _check_channel_limits(
        self, channel_cfg: dict, content_json: dict, severity: str
    ) -> list[LintIssue]:
        issues: list[LintIssue] = []
        fields = channel_cfg.get("fields") or {}

        def limit_issue(code: str, path: str, limit: int, actual: int) -> LintIssue:
            return LintIssue(
                code=code,
                severity=severity,
                path=path,
                message=f"limit {limit} exceeded, actual {actual}",
            )

        for name, spec in fields.items():
            if name == "*":  # wildcard: every top-level string field
                limit = int(spec["max_chars"])
                for key, value in content_json.items():
                    if isinstance(value, str) and len(value) > limit:
                        issues.append(
                            limit_issue(CODE_CHANNEL_LIMIT, key, limit, len(value))
                        )
                continue
            value = content_json.get(name)
            if isinstance(value, str):
                limit = int(spec["max_chars"])
                if len(value) > limit:
                    issues.append(
                        limit_issue(CODE_CHANNEL_LIMIT, name, limit, len(value))
                    )

        for name, spec in (channel_cfg.get("lists") or {}).items():
            value = content_json.get(name)
            if isinstance(value, list):
                limit = int(spec["max_count"])
                if len(value) > limit:
                    issues.append(
                        limit_issue(CODE_TAG_LIMIT, name, limit, len(value))
                    )
        return issues

    def _check_placeholders(
        self, rule_cfg: dict, field_texts: list[tuple[str, str]], severity: str
    ) -> list[LintIssue]:
        issues: list[LintIssue] = []
        allowlist = set(rule_cfg.get("allowlist") or [])
        for path, text in field_texts:
            for match in _BRACKET_PLACEHOLDER_RE.finditer(text):
                issues.append(
                    LintIssue(
                        code=CODE_PLACEHOLDER,
                        severity=severity,
                        path=path,
                        message=f"residual desensitization placeholder: {match.group(0)}",
                    )
                )
            for match in _VARIABLE_RE.finditer(text):
                name = match.group(1).strip()
                if name in allowlist:
                    continue
                issues.append(
                    LintIssue(
                        code=CODE_PLACEHOLDER,
                        severity=severity,
                        path=path,
                        message=f"unrendered template variable: {{{{{name}}}}}",
                    )
                )
        return issues

    def _check_fabricated_numbers(
        self,
        channel_cfg: dict,
        content_json: dict,
        field_texts: list[tuple[str, str]],
        severity: str,
    ) -> list[LintIssue]:
        """Numbers/percentages in copy fields that do not appear in the
        non-copy input fields are flagged as ``warn`` (fabricated-data guard).

        Number collection scope: every value of content_json that is NOT a
        declared copy field (fields) or list field (lists, e.g. topic tags —
        tag names are not copy and must not feed numbers into the source set)
        — numeric scalars and digits inside strings.
        Matching is literal token based ("5" does not match "5.0").
        """
        issues: list[LintIssue] = []

        def collect_numbers(node: Any) -> None:
            if isinstance(node, bool) or node is None:
                return
            if isinstance(node, (int, float)):
                known.add(str(node))
            elif isinstance(node, str):
                known.update(_NUMBER_TOKEN_RE.findall(node))
            elif isinstance(node, dict):
                for v in node.values():
                    collect_numbers(v)
            elif isinstance(node, list):
                for v in node:
                    collect_numbers(v)

        known: set[str] = set()
        fields_cfg = channel_cfg.get("fields") or {}
        wildcard = "*" in fields_cfg
        copy_fields = {k for k in fields_cfg if k != "*"}
        list_fields = set(channel_cfg.get("lists") or {})
        for key, value in content_json.items():
            if wildcard or key in copy_fields or key in list_fields:
                continue  # copy fields and tag lists are the checked side,
                # not the source side
            collect_numbers(value)

        for path, text in field_texts:
            top_field = path.split(".")[0].split("[")[0]
            if wildcard or top_field in copy_fields:
                for token in _NUMBER_TOKEN_RE.findall(text):
                    if token not in known:
                        issues.append(
                            LintIssue(
                                code=CODE_FABRICATED_NUMBER,
                                severity=severity,
                                path=path,
                                message=f"number {token} does not appear in the input data (possible fabricated figure)",
                            )
                        )
        return issues

    def _check_emoji(
        self, rule_cfg: dict, field_texts: list[tuple[str, str]], severity: str
    ) -> list[LintIssue]:
        limit = int(rule_cfg.get("max_count", 8))
        total = 0
        worst_path, worst_count = "", 0
        for path, text in field_texts:
            count = len(_EMOJI_SEQ_RE.findall(text))
            total += count
            if count > worst_count:
                worst_path, worst_count = path, count
        if total > limit:
            return [
                LintIssue(
                    code=CODE_EMOJI_LIMIT,
                    severity=severity,
                    path=worst_path or "$",
                    message=f"emoji count {total} exceeds limit {limit}",
                )
            ]
        return []

    def _check_urls(
        self, field_texts: list[tuple[str, str]], severity: str
    ) -> list[LintIssue]:
        issues: list[LintIssue] = []
        for path, text in field_texts:
            for match in _URL_RE.finditer(text):
                issues.append(
                    LintIssue(
                        code=CODE_URL,
                        severity=severity,
                        path=path,
                        message=f"URL is not allowed; the sign-up entry point must use {{{{signup_link}}}}: {match.group(0)}",
                    )
                )
        return issues
