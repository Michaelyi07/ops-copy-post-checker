# -*- coding: utf-8 -*-
"""API contract: check() signature, LintIssue fields, purity, unknown channel."""
import copy
import dataclasses

from ops_copy_linter import CODE_SUPERLATIVE, LintIssue, OpsCopyLinter

linter = OpsCopyLinter()


def test_check_returns_list_of_lint_issue_with_exact_fields():
    issues = linter.check("red", {"title": "全网最好的活动"})
    assert isinstance(issues, list)
    assert issues
    for issue in issues:
        assert isinstance(issue, LintIssue)
        assert [f.name for f in dataclasses.fields(LintIssue)] == [
            "code", "severity", "path", "message",
        ]


def test_severity_vocabulary_is_error_or_warn():
    issues = linter.check("red", {"title": "最好的 {{event_title}} https://x.com 🎉🚀🔥✨💛📚🍀🎈☕"})
    assert issues
    assert {i.severity for i in issues} <= {"error", "warn"}


def test_check_does_not_modify_input():
    content = {
        "title": "最好的 {{event_title}}",
        "body": "联系 [[PHONE_1]] 或 https://example.com",
        "topic_tags": ["a", "b"],
        "data": {"n": 5},
    }
    snapshot = copy.deepcopy(content)
    linter.check("red", content)
    assert content == snapshot  # pure function: input untouched


def test_unknown_channel_still_applies_content_rules():
    # unknown channel: no field limits/number scope, content-level rules still run
    issues = linter.check("unknown_channel", {"title": "最好的活动"})
    assert any(i.code == CODE_SUPERLATIVE for i in issues)


def test_two_instances_are_independent():
    a = OpsCopyLinter()
    b = OpsCopyLinter()
    assert a.rules_path == b.rules_path


def test_clean_copy_returns_empty_list():
    assert linter.check("red", {"title": "读书会", "body": "周六见。"}) == []
