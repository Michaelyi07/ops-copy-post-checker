# -*- coding: utf-8 -*-
"""Rule 4: numbers/percentages absent from the input data -> warn."""
from ops_copy_linter import CODE_FABRICATED_NUMBER, OpsCopyLinter

linter = OpsCopyLinter()


def _number_issues(channel, content_json):
    return [i for i in linter.check(channel, content_json) if i.code == CODE_FABRICATED_NUMBER]


# ---- positive cases (unsourced number -> warn) ----

def test_red_title_number_not_in_input_is_warn():
    content = {"title": "本场限时5折", "body": "欢迎参加", "data": {"discount": "10%"}}
    issues = _number_issues("red", content)
    assert issues and issues[0].severity == "warn"
    assert issues[0].path == "title"


def test_community_number_without_any_input_data_is_warn():
    content = {"content": "仅剩3个名额，速来报名。"}
    issues = _number_issues("community", content)
    assert issues and issues[0].severity == "warn"


def test_wechat_mp_percent_not_in_input_is_warn():
    content = {"title": "会员日", "summary": "满200减30", "data": {"coupon": "满100减20"}}
    issues = _number_issues("wechat_mp", content)
    paths = {i.path for i in issues}
    assert "summary" in paths
    assert all(i.severity == "warn" for i in issues)


# ---- negative cases (sourced or number-free copy -> no warn) ----

def test_red_title_number_present_in_input_no_warn():
    content = {"title": "低至10%", "body": "全场参与", "data": {"discount": "10%"}}
    assert _number_issues("red", content) == []


def test_numeric_input_value_sourced_no_warn():
    content = {"title": "仅剩5个名额", "data": {"stock": 5}}
    assert _number_issues("red", content) == []


def test_copy_without_numbers_no_warn():
    content = {"title": "秋日读书会", "body": "欢迎带一本书来交换。", "data": {"seats": 20}}
    assert _number_issues("red", content) == []


def test_tag_list_numbers_cannot_feed_the_source_side():
    # a fabricated "5" hidden in body must not be excused by a digit inside a tag name
    content = {
        "title": "ok",
        "body": "仅剩5个名额",
        "topic_tags": ["tag5", "city"],
    }
    issues = _number_issues("red", content)
    assert issues and issues[0].path == "body" and issues[0].severity == "warn"


def test_tag_list_items_are_not_checked_as_copy():
    content = {"title": "读书会", "topic_tags": ["3rd_annual", "city"]}
    assert _number_issues("red", content) == []
