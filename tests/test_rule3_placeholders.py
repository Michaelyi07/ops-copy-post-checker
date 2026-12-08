# -*- coding: utf-8 -*-
"""Rule 3 + AC3: residual placeholders are errors, {{signup_link}} is exempt."""
from ops_copy_linter import CODE_PLACEHOLDER, OpsCopyLinter

linter = OpsCopyLinter()


# ---- positive cases (residual placeholder -> error) ----

def test_bracket_desensitization_placeholder_is_error():
    issues = linter.check("red", {"title": "报名成功", "body": "请联系 [[PHONE_1]] 获取详情"})
    assert any(
        i.code == CODE_PLACEHOLDER and i.severity == "error" and i.path == "body"
        for i in issues
    )


def test_unrendered_event_title_variable_is_error():
    issues = linter.check("community", {"content": "欢迎参加 {{event_title}}！"})
    assert any(
        i.code == CODE_PLACEHOLDER and i.severity == "error" and i.path == "content"
        for i in issues
    )


def test_unrendered_variable_in_red_title_is_error():
    issues = linter.check("red", {"title": "{{event_title}} 报名开启", "body": "详见正文"})
    assert any(i.code == CODE_PLACEHOLDER and i.path == "title" for i in issues)


# ---- AC3 ----

def test_signup_link_does_not_throw_any_error():
    content = {
        "title": "会员活动报名",
        "body": "点击 {{signup_link}} 完成报名，名额有限。",
    }
    issues = linter.check("red", content)
    assert issues == []  # neither placeholder nor URL nor any other error


def test_signup_link_vs_event_title_contrast():
    clean = linter.check("community", {"content": "报名入口 {{signup_link}}"})
    dirty = linter.check("community", {"content": "活动名 {{event_title}}"})
    assert clean == []
    assert any(i.code == CODE_PLACEHOLDER and i.severity == "error" for i in dirty)


# ---- negative cases (fully rendered copy -> no placeholder issue) ----

def test_fully_rendered_copy_no_issue():
    issues = linter.check("community", {"content": "本周五会员茶话会，报名入口见 {{signup_link}}。"})
    assert not [i for i in issues if i.code == CODE_PLACEHOLDER]


def test_plain_text_without_placeholders_no_issue():
    issues = linter.check("red", {"title": "手作体验", "body": "材料全部现场提供。"})
    assert not [i for i in issues if i.code == CODE_PLACEHOLDER]


def test_variable_name_with_space_is_still_unrendered():
    issues = linter.check("community", {"content": "欢迎参加 {{unknown var}}！"})
    assert any(i.code == CODE_PLACEHOLDER and i.path == "content" for i in issues)
