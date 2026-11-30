"""
Детектор нестабильных (flaky) тестов: запускает набор N раз на ОДНОМ И ТОМ ЖЕ коде
и считает, сколько раз упал каждый тест.

  0 % падений          — стабильный тест;
  100 % падений        — стабильный провал (вероятная регрессия, воспроизводится всегда);
  между 0 и 100 %      — нестабильный (flaky) тест: результат меняется без изменения кода.

Запуск:  python tools/flaky_detector.py 20 [аргументы pytest]
"""
import collections
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 20
extra = sys.argv[2:]
fails = collections.Counter()
seen = set()
for i in range(runs):
    xml = Path(tempfile.gettempdir()) / f"flaky_run_{i}.xml"
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:randomly", f"--junitxml={xml}", *extra],
                   capture_output=True, text=True)
    for tc in ET.parse(xml).getroot().iter("testcase"):
        name = f"{tc.get('classname').split('.')[-1]}::{tc.get('name')}"
        seen.add(name)
        if tc.find("failure") is not None or tc.find("error") is not None:
            fails[name] += 1
    print(f"прогон {i + 1}/{runs}: упало {sum(1 for tc in ET.parse(xml).getroot().iter('testcase') if tc.find('failure') is not None or tc.find('error') is not None)}")

result = {"runs": runs, "tests": len(seen), "failures": {}}
print(f"\nТестов: {len(seen)}, прогонов: {runs}")
for name in sorted(seen):
    n = fails[name]
    if n:
        kind = "СТАБИЛЬНЫЙ ПРОВАЛ (регрессия?)" if n == runs else "FLAKY (нестабильный)"
        print(f"  {n:2}/{runs} ({100 * n / runs:5.1f} %)  {kind:30} {name}")
        result["failures"][name] = {"failed": n, "rate": round(100 * n / runs, 1), "kind": "regression" if n == runs else "flaky"}
if not fails:
    print("  Все тесты стабильны: 0 падений.")
Path("flaky_report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
