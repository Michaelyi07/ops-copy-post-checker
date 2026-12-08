# Ops Copy Post-Checker (OpsCopyLinter)

Pure-function linter for operational copy: `OpsCopyLinter.check(channel, content_json) -> list[LintIssue(code, severity, path, message)]`. All rule thresholds live in configuration — `config/ops/lint_rules.yaml` and `config/ops/forbidden_words.txt` — no thresholds are hardcoded. The checker never modifies its input and never sends any content.

All data fictional; no real personal or enterprise information; no client name.

## Rules (six categories)

| # | Rule | Default severity | Code | Config |
|---|---|---|---|---|
| 1 | Advertising-law superlative words (e.g. 「最」「第一」「顶级」「国家级」「唯一」) hit | error | `SUPERLATIVE_WORD` | `forbidden_words.txt` (one word per line; CJK substring match, ASCII words must not be flanked by ASCII alphanumerics — CJK neighbors still count as boundaries, so 「这是best的选择」 hits and "bestseller" does not) |
| 2 | Channel character limits — 公众号(wechat_mp) title ≤ 64 / summary ≤ 120; 小红书(red) title ≤ 20 / body ≤ 1000 / topic tags ≤ 10; 社群(community) content ≤ 300; 订阅消息(subscription) every top-level string field ≤ 20 | error | `CHANNEL_LIMIT_EXCEEDED` / `TOPIC_TAG_LIMIT_EXCEEDED` | `channels:` section; character count = Python `len()` (CJK counts as characters) |
| 3 | Residual placeholders — desensitization `[[PHONE_1]]`-style brackets and unrendered `{{variables}}` (any content between the braces that is not allowlisted); `{{signup_link}}` exempt | error | `RESIDUAL_PLACEHOLDER` | `rules.residual_placeholders.allowlist` |
| 4 | Numbers/percentages in copy that do not appear in the input data | warn | `FABRICATED_NUMBER` | `rules.fabricated_numbers` |
| 5 | More than 8 emoji across the copy (a ZWJ-joined sequence such as 👨‍👩‍👧 counts as one) | warn | `EMOJI_LIMIT_EXCEEDED` | `rules.emoji.max_count` |
| 6 | Any URL present (the sign-up entry must use `{{signup_link}}`) | error | `URL_NOT_ALLOWED` | `rules.url_present` |

Rule 4 scope: the source-side number set is collected from every value of `content_json` that is **not** a declared copy field or list field of the channel (numeric scalars plus digits inside strings). Matching is literal-token based (`"5"` does not match `"5.0"`). Topic-tag list items are tag names, not copy: they are excluded both as a checked side and as a source side, so a digit inside a tag name can never excuse a fabricated number in the copy.

Rule 6 URL scope: explicit `http(s)://` links, `www.` prefixes, and bare dotted domains (optionally with a path, e.g. `example.com/page`, `t.cn/abc`).

Every rule's `severity` is also read from the config (`rules.<key>.severity`); the defaults in the table above match the shipped `lint_rules.yaml`.

Unknown channels: content-level rules (1, 3, 5, 6) still run; field-based rules (2, 4) are skipped because no field map is declared for that channel.

## What is inside

| Path | Content |
|---|---|
| `src/ops_copy_linter/linter.py` | `LintIssue` dataclass + `OpsCopyLinter` + the 6 rules |
| `config/ops/lint_rules.yaml` | channel limits + rule parameters (limits, toggles, severities, allowlist, emoji max) |
| `config/ops/forbidden_words.txt` | superlative word list, one word per line, `#` comments |
| `tests/` | 59 pytest cases across 8 files, parametrized positive/negative per rule |
| `verify_gates.py` | per-AC mechanical gate assertions |
| `evidence/` | recorded real command outputs |

Both config files are **re-read on every `check()` call**: edit them and the new limits take effect immediately, with zero code changes. Paths can be overridden via the `OPS_COPY_LINTER_RULES` and `OPS_COPY_LINTER_FORBIDDEN_WORDS` environment variables, or per instance: `OpsCopyLinter(rules_path=..., forbidden_words_path=...)`.

## Acceptance criteria mapping

| AC | Where |
|---|---|
| 1. Each of the 6 rule categories has positive and negative unit test cases, all pass | tests/test_rule1_superlative.py .. tests/test_rule6_urls.py — every rule file has both violation cases (positive) and clean-copy cases (negative), ≥2 each |
| 2. 21-character Xiaohongshu title returns error with path pointing at the title field | `tests/test_rule2_channel_limits.py::test_red_title_21_chars_error_and_path_points_to_title` |
| 3. `{{signup_link}}` raises nothing; unrendered `{{event_title}}` raises error | `tests/test_rule3_placeholders.py::test_signup_link_does_not_throw_any_error`, `::test_signup_link_vs_event_title_contrast` |
| 4. Editing the character limit in the config file takes effect with no code change | `tests/test_config_reload.py` — the YAML is rewritten between two `check()` calls on the same linter instance |

## Integration point (stub swap-in point)

The review queue calls `OpsCopyLinter().check(channel, content_json)` next to the draft and renders the returned `LintIssue` list; the checker itself is read-only and stateless apart from config files. The review-queue page build is a separate ticket and is not part of this deliverable. This component is a pure Python library with no database dependency, so the ticket's shared table columns (org_id etc.) do not apply here; it can be imported directly by the ops-assistance FastAPI service (Python 3.11+ / FastAPI / SQLAlchemy 2 / PostgreSQL 16 stack) as a plain module.

## Running

Requires Python 3.11+ and PyYAML.

```bash
pip install pyyaml pytest
python -m pytest tests/ -v
python verify_gates.py
```

A recorded full run (58 passed) is in `evidence/pytest_output.txt`.
