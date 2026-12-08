# -*- coding: utf-8 -*-
"""AC4: editing the character limit in the config file takes effect with
zero code changes — verified by rewriting the YAML between two check() calls
on the very same linter instance."""
import shutil

import yaml

from ops_copy_linter import CODE_CHANNEL_LIMIT, OpsCopyLinter

TITLE_15 = "测试" * 7 + "标"  # exactly 15 characters
assert len(TITLE_15) == 15


def _write_rules(tmp_path, red_title_max_chars):
    src = OpsCopyLinter().rules_path
    dst = tmp_path / "lint_rules.yaml"
    shutil.copyfile(src, dst)
    # keep the word list next to the copied rules file (default sibling lookup)
    shutil.copyfile(src.parent / "forbidden_words.txt", tmp_path / "forbidden_words.txt")
    with open(dst, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["channels"]["red"]["fields"]["title"]["max_chars"] = red_title_max_chars
    with open(dst, "w", encoding="utf-8") as fh:
        yaml.safe_dump(cfg, fh, allow_unicode=True)
    return dst


def test_config_only_limit_change_takes_effect_without_code_change(tmp_path):
    rules_file = _write_rules(tmp_path, red_title_max_chars=20)
    linter = OpsCopyLinter(rules_path=rules_file)

    # 15 chars, limit 20 -> no error
    content = {"title": TITLE_15}
    assert linter.check("red", content) == []

    # edit the YAML only: limit 20 -> 10; same linter, same content
    with open(rules_file, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["channels"]["red"]["fields"]["title"]["max_chars"] = 10
    with open(rules_file, "w", encoding="utf-8") as fh:
        yaml.safe_dump(cfg, fh, allow_unicode=True)

    issues = linter.check("red", content)
    hit = [i for i in issues if i.code == CODE_CHANNEL_LIMIT and i.path == "title"]
    assert len(hit) == 1 and hit[0].severity == "error"


def test_editing_limit_back_restores_original_behavior(tmp_path):
    rules_file = _write_rules(tmp_path, red_title_max_chars=10)
    linter = OpsCopyLinter(rules_path=rules_file)
    content = {"title": TITLE_15}
    assert linter.check("red", content)  # 15 > 10 -> error

    with open(rules_file, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["channels"]["red"]["fields"]["title"]["max_chars"] = 64
    with open(rules_file, "w", encoding="utf-8") as fh:
        yaml.safe_dump(cfg, fh, allow_unicode=True)
    assert linter.check("red", content) == []  # 15 <= 64 -> clean


def test_forbidden_words_file_edit_takes_effect_without_code_change(tmp_path):
    rules_file = _write_rules(tmp_path, red_title_max_chars=20)
    words_file = tmp_path / "forbidden_words.txt"
    words_file.write_text("最\n", encoding="utf-8")
    linter = OpsCopyLinter(rules_path=rules_file, forbidden_words_path=words_file)
    content = {"title": "最好的活动"}

    assert any(i.code == "SUPERLATIVE_WORD" for i in linter.check("red", content))

    words_file.write_text("# empty list\n", encoding="utf-8")
    assert linter.check("red", content) == []
