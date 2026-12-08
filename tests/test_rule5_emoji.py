# -*- coding: utf-8 -*-
"""Rule 5: more than 8 emoji across the copy -> warn."""
from ops_copy_linter import CODE_EMOJI_LIMIT, OpsCopyLinter

linter = OpsCopyLinter()
EIGHT = "🎉🚀🔥✨💛📚🍀🎈"   # exactly 8 emoji
NINE = EIGHT + "☕"            # exactly 9 emoji
assert len(EIGHT) == 8 and len(NINE) == 9


def _emoji_issues(channel, content_json):
    return [i for i in linter.check(channel, content_json) if i.code == CODE_EMOJI_LIMIT]


# ---- positive cases (over the limit -> warn) ----

def test_nine_emoji_in_one_field_is_warn():
    content = {"title": "ok", "body": f"冲鸭{NINE}"}
    issues = _emoji_issues("red", content)
    assert issues and issues[0].severity == "warn"
    assert issues[0].path == "body"


def test_emoji_count_sums_across_fields():
    content = {"title": "中秋活动🎉🚀🔥", "content": "报名从速✨💛📚🍀🎈☕"}
    issues = _emoji_issues("community", content)
    assert issues and issues[0].severity == "warn"


# ---- negative cases (at or under the limit -> no warn) ----

def test_exactly_eight_emoji_no_warn():
    content = {"title": "ok", "body": f"冲鸭{EIGHT}"}
    assert _emoji_issues("red", content) == []


def test_no_emoji_no_warn():
    content = {"title": "读书会", "body": "本周六见。"}
    assert _emoji_issues("red", content) == []


def test_zwj_family_emoji_counts_as_one():
    # each ZWJ-joined family sequence is ONE emoji; 8 sequences = at the limit
    content = {"content": "👨‍👩‍👧" * 8}
    issues = _emoji_issues("community", content)
    assert issues == []
    content9 = {"content": "👨‍👩‍👧" * 9}
    issues9 = _emoji_issues("community", content9)
    assert issues9 and issues9[0].severity == "warn"
