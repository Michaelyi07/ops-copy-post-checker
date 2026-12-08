# -*- coding: utf-8 -*-
"""AC2 + channel character limits: error on exceed, path points at the field."""
import pytest

from ops_copy_linter import CODE_CHANNEL_LIMIT, CODE_TAG_LIMIT, LintIssue, OpsCopyLinter

linter = OpsCopyLinter()


def _issues(channel, content_json):
    return linter.check(channel, content_json)


def _codes(channel, content_json):
    return {i.code for i in _issues(channel, content_json)}


# ---- positive cases (violation -> error) ----

def test_wechat_mp_title_65_chars_is_error():
    issues = _issues("wechat_mp", {"title": "标" * 65})
    assert [i for i in issues if i.code == CODE_CHANNEL_LIMIT]
    issue = next(i for i in issues if i.code == CODE_CHANNEL_LIMIT)
    assert issue.severity == "error"
    assert issue.path == "title"


def test_wechat_mp_summary_121_chars_is_error():
    issues = _issues("wechat_mp", {"title": "ok", "summary": "摘" * 121})
    assert any(
        i.code == CODE_CHANNEL_LIMIT and i.path == "summary" and i.severity == "error"
        for i in issues
    )


def test_red_body_1001_chars_is_error():
    issues = _issues("red", {"title": "ok", "body": "文" * 1001})
    assert any(i.code == CODE_CHANNEL_LIMIT and i.path == "body" for i in issues)


def test_red_topic_tags_11_is_error():
    tags = [f"tag{i}" for i in range(11)]
    issues = _issues("red", {"title": "ok", "topic_tags": tags})
    assert any(i.code == CODE_TAG_LIMIT and i.path == "topic_tags" for i in issues)


def test_community_content_301_chars_is_error():
    issues = _issues("community", {"content": "社" * 301})
    assert any(i.code == CODE_CHANNEL_LIMIT and i.path == "content" for i in issues)


def test_subscription_any_field_21_chars_is_error():
    issues = _issues("subscription", {"remark": "订" * 21})
    assert any(i.code == CODE_CHANNEL_LIMIT and i.path == "remark" for i in issues)


# ---- AC2: RED title of exactly 21 characters ----

def test_red_title_21_chars_error_and_path_points_to_title():
    title_21 = "测试" * 10 + "标"  # exactly 21 characters
    assert len(title_21) == 21
    issues = _issues("red", {"title": title_21})
    hit = [i for i in issues if i.code == CODE_CHANNEL_LIMIT and i.path == "title"]
    assert len(hit) == 1
    assert hit[0].severity == "error"


# ---- negative cases (within limit -> no channel-limit issue) ----

@pytest.mark.parametrize(
    "channel, content_json",
    [
        ("wechat_mp", {"title": "标" * 64, "summary": "摘" * 120}),
        ("red", {"title": "测" * 20, "body": "文" * 1000}),
        ("red", {"title": "ok", "topic_tags": [f"tag{i}" for i in range(10)]}),
        ("community", {"content": "社" * 300}),
        ("subscription", {"remark": "订" * 20, "note": "备" * 20}),
    ],
)
def test_within_limits_yields_no_channel_limit_issue(channel, content_json):
    assert _codes(channel, content_json).isdisjoint({CODE_CHANNEL_LIMIT, CODE_TAG_LIMIT})


def test_check_returns_lint_issue_instances():
    issues = _issues("red", {"title": "测" * 21})
    assert issues and all(isinstance(i, LintIssue) for i in issues)
