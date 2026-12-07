"""Краткий отчёт о тестировании для страницы запуска GitHub Actions (Job Summary).

Запуск:  python tools/test_summary.py reports "Python 3.12"
Пометки # nosec: разбираются только собственные отчёты pytest/конвейера, внешние данные не читаются.
"""
import os
import sys
import xml.etree.ElementTree as ET  # nosec B405
from pathlib import Path

reports = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
label = sys.argv[2] if len(sys.argv) > 2 else ""
if not (reports / "junit.xml").exists():
    text = "## ❌ Тесты " + label + "\n\nОтчёт junit.xml не создан: pytest не смог запустить тесты (см. журнал шага).\n"
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)
    sys.exit(0)
root = ET.parse(reports / "junit.xml").getroot()  # nosec B314
suite = root if root.tag == "testsuite" else root.find("testsuite")
tests, fails = int(suite.get("tests")), int(suite.get("failures")) + int(suite.get("errors"))
skipped, duration = int(suite.get("skipped")), float(suite.get("time"))
cov = None
if (reports / "coverage.xml").exists():
    c = ET.parse(reports / "coverage.xml").getroot()  # nosec B314
    cov = (round(float(c.get("line-rate")) * 100, 1), round(float(c.get("branch-rate")) * 100, 1))

lines = [f"## {'✅' if not fails else '❌'} Тесты {label}", "",
         "| Всего | Прошли | Упали | Пропущены | Время |", "|---:|---:|---:|---:|---:|",
         f"| {tests} | {tests - fails - skipped} | {fails} | {skipped} | {duration:.1f} с |", ""]
if cov:
    lines += [f"**Покрытие кода:** строки {cov[0]} %, ветвления {cov[1]} %", ""]
failed = [tc for tc in suite.iter("testcase") if tc.find("failure") is not None or tc.find("error") is not None]
if failed:
    lines += ["### Упавшие тесты", "", "| Тест | Причина |", "|---|---|"]
    for tc in failed:
        node = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
        msg = (node.get("message") or "").replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| `{tc.get('classname').split('.')[-1]}::{tc.get('name')}` | {msg} |")
text = "\n".join(lines) + "\n"
print(text)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(text)
