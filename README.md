# SteamStore — CI/CD и непрерывное тестирование

[![CI/CD](https://github.com/svme-prxblem/steamstore-ci/actions/workflows/ci.yml/badge.svg)](https://github.com/svme-prxblem/steamstore-ci/actions/workflows/ci.yml)

Учебный магазин игр в стиле Steam (Python, FastAPI) с конвейером CI/CD на GitHub Actions.
ПР №14 «CI/CD и непрерывное тестирование», дисциплина АТОП · Уразов Санжар, ИС-46.

## Конвейер

```
Git → Build → Test → Analysis → Quality Gate → Deploy
```

| Этап | Что делает | Инструменты |
|---|---|---|
| **Git** | push в `main` или pull request запускает конвейер | Git, GitHub |
| **Build** | установка зависимостей, проверка компиляции, сборка пакета | pip, `python -m build` |
| **Test** | smoke-, unit- и UI-тесты на Python 3.11 / 3.12 / 3.13, покрытие кода | pytest, Playwright, pytest-cov |
| **Analysis** | статический анализ стиля, ошибок, сложности и безопасности | ruff, bandit |
| **Quality Gate** | проверка критериев из `quality_gate.json` | `tools/quality_gate.py` |
| **Deploy** | публикация витрины и отчётов на GitHub Pages (только `main`) | GitHub Pages |

### Критерии Quality Gate (`quality_gate.json`)
- тестов ≥ 80, упавших — 0;
- покрытие строк ≥ 90 %, ветвлений ≥ 85 %;
- замечаний ruff — 0;
- уязвимостей bandit уровня High и Medium — 0;
- время тестов ≤ 120 с.

### Артефакты запуска
`build-dist` (wheel + sdist), `test-reports-py3.xx` (JUnit XML, HTML-отчёт, покрытие XML/HTML),
`analysis-reports` (ruff.json, bandit.json). Хранятся 30 дней.

## Локальный запуск
```bash
pip install -r requirements.txt
python -m playwright install chromium
pytest                                   # тесты
pytest --cov=steamstore --cov-branch     # тесты с покрытием
ruff check . && bandit -c pyproject.toml -r steamstore tools   # статический анализ
uvicorn steamstore.web:app --port 8000   # витрина: http://127.0.0.1:8000
```
