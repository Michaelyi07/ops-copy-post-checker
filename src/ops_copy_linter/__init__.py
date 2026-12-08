# -*- coding: utf-8 -*-
"""ops_copy_linter — config-driven operational copy post-checker."""
from .linter import (
    CODE_CHANNEL_LIMIT,
    CODE_EMOJI_LIMIT,
    CODE_FABRICATED_NUMBER,
    CODE_PLACEHOLDER,
    CODE_SUPERLATIVE,
    CODE_TAG_LIMIT,
    CODE_URL,
    LintIssue,
    OpsCopyLinter,
)

__all__ = [
    "OpsCopyLinter",
    "LintIssue",
    "CODE_SUPERLATIVE",
    "CODE_CHANNEL_LIMIT",
    "CODE_TAG_LIMIT",
    "CODE_PLACEHOLDER",
    "CODE_FABRICATED_NUMBER",
    "CODE_EMOJI_LIMIT",
    "CODE_URL",
]
