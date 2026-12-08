# -*- coding: utf-8 -*-
"""Rule 1: advertising-law superlative words from forbidden_words.txt -> error."""
from ops_copy_linter import CODE_SUPERLATIVE, OpsCopyLinter

linter = OpsCopyLinter()


def _superlative_paths(channel, content_json):
    return [i.path for i in linter.check(channel, content_json) if i.code == CODE_SUPERLATIVE]


# ---- positive cases (superlative word present -> error) ----

def test_red_title_with_superlative_is_error():
    issues = linter.check("red", {"title": "全网最好的工作坊"})
    assert any(
        i.code == CODE_SUPERLATIVE and i.severity == "error" and i.path == "title"
        for i in issues
    )


def test_red_body_with_two_superlatives_reports_hits():
    issues = linter.check("red", {"title": "新品上市", "body": "国家级认证，行业第一"})
    paths = _superlative_paths("red", {"title": "新品上市", "body": "国家级认证，行业第一"})
    assert paths == ["body", "body"]
    assert all(i.severity == "error" for i in issues if i.code == CODE_SUPERLATIVE)


def test_wechat_mp_summary_with_unique_is_error():
    issues = linter.check("wechat_mp", {"title": "会员活动", "summary": "全城唯一的机会"})
    assert any(i.code == CODE_SUPERLATIVE and i.path == "summary" for i in issues)


def test_ascii_superlative_word_boundary_hit():
    issues = linter.check("red", {"title": "the best workshop in town"})
    assert any(i.code == CODE_SUPERLATIVE and i.path == "title" for i in issues)


# ---- negative cases (clean copy -> no superlative issue) ----

def test_clean_red_copy_no_issue():
    issues = linter.check("red", {"title": "秋日手作工作坊", "body": "本周六下午三点开始，欢迎报名。"})
    assert not [i for i in issues if i.code == CODE_SUPERLATIVE]


def test_clean_wechat_mp_copy_no_issue():
    issues = linter.check("wechat_mp", {"title": "会员沙龙", "summary": "十位会员分享资源对接经验。"})
    assert not [i for i in issues if i.code == CODE_SUPERLATIVE]


def test_ascii_word_inside_other_word_not_hit():
    # "bestseller" must not trigger the ASCII word "best" (word-boundary match)
    issues = linter.check("red", {"title": "bestseller books corner"})
    assert not [i for i in issues if i.code == CODE_SUPERLATIVE]


def test_ascii_word_with_cjk_neighbors_is_hit():
    # CJK adjacency must not defeat the word boundary (\b pitfall regression)
    issues = linter.check("red", {"title": "这是best的选择"})
    assert any(i.code == CODE_SUPERLATIVE and i.path == "title" for i in issues)
    issues2 = linter.check("red", {"title": "年度best榜单"})
    assert any(i.code == CODE_SUPERLATIVE for i in issues2)
