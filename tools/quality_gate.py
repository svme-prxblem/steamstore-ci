"""
Quality Gate — проверка результатов конвейера по критериям из quality_gate.json.

Читает отчёты этапов Test и Analysis:
    reports/junit.xml      — результаты pytest
    reports/coverage.xml   — покрытие кода (coverage.py, Cobertura XML)
    reports/ruff.json      — замечания линтера ruff
    reports/bandit.json    — замечания анализатора безопасности bandit
Печатает таблицу, пишет сводку в GitHub (GITHUB_STEP_SUMMARY) и завершается с кодом 1,
если хотя бы один критерий не выполнен — тогда конвейер останавливается и Deploy не выполняется.

Запуск:  python tools/quality_gate.py reports
Пометки # nosec: разбираются только собственные отчёты pytest/конвейера, внешние данные не читаются.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET  # nosec B405
from pathlib import Path

REPORTS = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
RULES = json.loads((Path(__file__).resolve().parent.parent / "quality_gate.json").read_text(encoding="utf-8"))


def junit_stats(path):
    root = ET.parse(path).getroot()  # nosec B314
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    tests = int(suite.get("tests"))
    failed = int(suite.get("failures")) + int(suite.get("errors"))
    return tests, failed, float(suite.get("time"))


def coverage_stats(path):
    root = ET.parse(path).getroot()  # nosec B314
    return round(float(root.get("line-rate")) * 100, 1), round(float(root.get("branch-rate")) * 100, 1)


def main():
    tests, failed, duration = junit_stats(REPORTS / "junit.xml")
    line_cov, branch_cov = coverage_stats(REPORTS / "coverage.xml")
    lint = len(json.loads((REPORTS / "ruff.json").read_text(encoding="utf-8")))
    bandit = json.loads((REPORTS / "bandit.json").read_text(encoding="utf-8"))["results"]
    sec_high = sum(1 for r in bandit if r["issue_severity"] == "HIGH")
    sec_medium = sum(1 for r in bandit if r["issue_severity"] == "MEDIUM")

    checks = [
        ("Выполнено тестов", tests, f"≥ {RULES['min_tests']}", tests >= RULES["min_tests"]),
        ("Упавших тестов", failed, f"≤ {RULES['max_failed_tests']}", failed <= RULES["max_failed_tests"]),
        ("Покрытие строк, %", line_cov, f"≥ {RULES['min_line_coverage']}", line_cov >= RULES["min_line_coverage"]),
        ("Покрытие ветвлений, %", branch_cov, f"≥ {RULES['min_branch_coverage']}",
         branch_cov >= RULES["min_branch_coverage"]),
        ("Замечаний линтера (ruff)", lint, f"≤ {RULES['max_lint_errors']}", lint <= RULES["max_lint_errors"]),
        ("Уязвимостей High (bandit)", sec_high, f"≤ {RULES['max_security_high']}",
         sec_high <= RULES["max_security_high"]),
        ("Уязвимостей Medium (bandit)", sec_medium, f"≤ {RULES['max_security_medium']}",
         sec_medium <= RULES["max_security_medium"]),
        ("Время тестов, с", round(duration, 1), f"≤ {RULES['max_test_duration_sec']}",
         duration <= RULES["max_test_duration_sec"]),
    ]
    passed = all(ok for *_, ok in checks)

    print(f"{'Критерий':32} {'Факт':>8}  {'Порог':>8}  Результат")
    for name, value, rule, ok in checks:
        print(f"{name:32} {value!s:>8}  {rule:>8}  {'OK' if ok else 'НЕ ПРОЙДЕН'}")
        if not ok:
            print(f"::error title=Quality Gate::{name}: {value} (требуется {rule})")
    print("\nQUALITY GATE:", "PASSED" if passed else "FAILED")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## {'✅' if passed else '❌'} Quality Gate: {'PASSED' if passed else 'FAILED'}\n\n")
            f.write("| Критерий | Факт | Порог | Результат |\n|---|---:|---:|:---:|\n")
            for name, value, rule, ok in checks:
                f.write(f"| {name} | {value} | {rule} | {'✅' if ok else '❌'} |\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
