"""
Детектор нестабильных (flaky) тестов: запускает набор N раз на ОДНОМ И ТОМ ЖЕ коде
и считает, сколько раз упал каждый тест.

  0 % падений          — стабильный тест;
  100 % падений        — стабильный провал (вероятная регрессия, воспроизводится всегда);
  между 0 и 100 %      — нестабильный (flaky) тест: результат меняется без изменения кода.

Запуск:  python tools/flaky_detector.py 20 [аргументы pytest]
Пометки # nosec: разбираются только собственные отчёты pytest/конвейера, внешние данные не читаются.
"""
import collections
import json
import subprocess  # nosec B404
import sys
import tempfile
import xml.etree.ElementTree as ET  # nosec B405
from pathlib import Path

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 20
extra = sys.argv[2:]
fails = collections.Counter()
seen = set()
for i in range(runs):
    xml = Path(tempfile.gettempdir()) / f"flaky_run_{i}.xml"
    # bandit B603: фиксированная команда без shell
    subprocess.run(  # nosec B603
        [sys.executable, "-m", "pytest", "-q", "-p", "no:randomly", f"--junitxml={xml}", *extra],
        capture_output=True, text=True,
    )
    failed_now = 0
    for tc in ET.parse(xml).getroot().iter("testcase"):  # nosec B314
        name = f"{tc.get('classname').split('.')[-1]}::{tc.get('name')}"
        seen.add(name)
        if tc.find("failure") is not None or tc.find("error") is not None:
            fails[name] += 1
            failed_now += 1
    print(f"прогон {i + 1}/{runs}: упало {failed_now}")

result = {"runs": runs, "tests": len(seen), "failures": {}}
print(f"\nТестов: {len(seen)}, прогонов: {runs}")
for name in sorted(seen):
    n = fails[name]
    if n:
        kind = "СТАБИЛЬНЫЙ ПРОВАЛ (регрессия?)" if n == runs else "FLAKY (нестабильный)"
        print(f"  {n:2}/{runs} ({100 * n / runs:5.1f} %)  {kind:30} {name}")
        result["failures"][name] = {
            "failed": n, "rate": round(100 * n / runs, 1), "kind": "regression" if n == runs else "flaky",
        }
if not fails:
    print("  Все тесты стабильны: 0 падений.")
Path("flaky_report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
