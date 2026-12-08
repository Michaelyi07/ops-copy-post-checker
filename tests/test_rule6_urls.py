# -*- coding: utf-8 -*-
"""Rule 6: any URL is an error; the sign-up entry must use {{signup_link}}."""
from ops_copy_linter import CODE_URL, OpsCopyLinter

linter = OpsCopyLinter()


def _url_issues(channel, content_json):
    return [i for i in linter.check(channel, content_json) if i.code == CODE_URL]


# ---- positive cases (URL present -> error) ----

def test_https_url_is_error():
    issues = _url_issues("red", {"title": "报名", "body": "详情见 https://example.com/signup"})
    assert issues and issues[0].severity == "error"
    assert issues[0].path == "body"


def test_www_url_is_error():
    issues = _url_issues("community", {"content": "官网 www.example.com 欢迎浏览"})
    assert issues and issues[0].severity == "error"


def test_url_in_wechat_mp_summary_is_error():
    issues = _url_issues("wechat_mp", {"title": "活动", "summary": "报名 http://t.cn/abc"})
    assert any(i.code == CODE_URL and i.path == "summary" for i in issues)


def test_bare_domain_with_path_is_error():
    issues = _url_issues("red", {"title": "报名", "body": "详情 example.com/page"})
    assert issues and issues[0].severity == "error"


def test_short_link_domain_is_error():
    issues = _url_issues("community", {"content": "报名 t.cn/abc 或 eventbrite.com/e/1"})
    assert len(issues) >= 1 and all(i.severity == "error" for i in issues)


def test_numbers_and_version_strings_are_not_urls():
    # bare-domain branch requires >=2 letters after the final dot;
    # {{signup_link}} has no dotted segment
    for text in ("圆周率是 3.14", "版本 v1.0 上线", "入口 {{signup_link}}"):
        assert _url_issues("red", {"title": text}) == []


# ---- negative cases (no URL -> no issue) ----

def test_signup_link_variable_is_not_a_url():
    content = {"title": "报名", "body": "报名入口 {{signup_link}}"}
    assert _url_issues("red", content) == []


def test_plain_text_without_url_no_issue():
    content = {"title": "会员活动", "body": "线下参加，无需预约。"}
    assert _url_issues("red", content) == []
