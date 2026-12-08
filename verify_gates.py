# -*- coding: utf-8 -*-
"""verify_gates.py — per-gate verification skeleton.

每闸一条 gate(name, ok, detail)；退出码 0=全过。闸口清单按本单验收标准填。
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

results: list[tuple[str, bool, str]] = []


def gate(name: str, ok: bool, detail: str) -> None:
    results.append((name, ok, detail))


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from ops_copy_linter import CODE_CHANNEL_LIMIT, CODE_PLACEHOLDER, OpsCopyLinter

    linter = OpsCopyLinter()

    # AC2: 21-character RED title -> error with path == "title"
    title_21 = "测试" * 10 + "标"
    issues = [i for i in linter.check("red", {"title": title_21})
              if i.code == CODE_CHANNEL_LIMIT and i.path == "title"]
    gate("AC2 red title 21 chars -> error, path=title",
         len(title_21) == 21 and len(issues) == 1 and issues[0].severity == "error",
         f"len={len(title_21)}, issues={[str(i) for i in issues]}")

    # AC3: {{signup_link}} clean; {{event_title}} unrendered -> error
    clean = linter.check("red", {"title": "报名", "body": "入口 {{signup_link}}"})
    dirty = linter.check("community", {"content": "活动 {{event_title}}"})
    gate("AC3 signup_link clean, event_title error",
         clean == [] and any(i.code == CODE_PLACEHOLDER for i in dirty),
         f"clean={clean}, dirty={[str(i) for i in dirty]}")

    # AC4: config-only limit change takes effect with zero code change
    import shutil, tempfile
    import yaml as _yaml

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        shutil.copyfile(linter.rules_path, tdp / "lint_rules.yaml")
        shutil.copyfile(linter.rules_path.parent / "forbidden_words.txt",
                        tdp / "forbidden_words.txt")
        tmp_linter = OpsCopyLinter(rules_path=tdp / "lint_rules.yaml")
        content = {"title": "测试" * 7 + "标"}  # 15 chars
        before = tmp_linter.check("red", content)
        with open(tdp / "lint_rules.yaml", "r", encoding="utf-8") as fh:
            cfg = _yaml.safe_load(fh)
        cfg["channels"]["red"]["fields"]["title"]["max_chars"] = 10
        with open(tdp / "lint_rules.yaml", "w", encoding="utf-8") as fh:
            _yaml.safe_dump(cfg, fh, allow_unicode=True)
        after = [i for i in tmp_linter.check("red", content) if i.code == CODE_CHANNEL_LIMIT]
        gate("AC4 config-only limit change takes effect",
             before == [] and len(after) == 1 and after[0].path == "title",
             f"before={before}, after={[str(i) for i in after]}")

    # AC1: pytest full suite green (executed, output shown)
    import subprocess
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-q"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(Path(__file__).resolve().parent),
    )
    tail = (proc.stdout or "").strip().splitlines()[-1:] or ["<no output>"]
    gate("AC1 pytest suite green", proc.returncode == 0 and "passed" in proc.stdout,
         f"exit={proc.returncode}, tail={tail[0]}")

    print("=" * 60)
    ok_all = True
    for name, ok, detail in results:
        ok_all = ok_all and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}\n       {detail}")
    print("=" * 60)
    print("ALL GATES:", "PASS" if ok_all else "FAIL")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
