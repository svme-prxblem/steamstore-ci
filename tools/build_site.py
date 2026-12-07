"""
Сборка статического сайта для этапа Deploy (GitHub Pages).

Сайт содержит:
  • витрину SteamStore — статический снимок каталога и страниц игр (рендерится через FastAPI TestClient);
  • отчёт о тестировании (pytest-html) и отчёт о покрытии кода (coverage HTML) из этапа Test;
  • страницу сборки: версия, коммит, дата, результат Quality Gate.

Запуск:  python tools/build_site.py --reports reports --out site
"""
import argparse
import html
import os
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # корень проекта — для импорта steamstore

from fastapi.testclient import TestClient  # noqa: E402

from steamstore import VERSION  # noqa: E402
from steamstore.web import app, store  # noqa: E402


def fix_links(page: str, depth: int) -> str:
    """Абсолютные ссылки приложения → относительные ссылки статического сайта."""
    up = "../" * depth
    page = re.sub(r"href='/app/(\d+)'", lambda m: f"href='{up}app/{m.group(1)}.html'", page)
    page = page.replace('href="/"', f'href="{up}index.html"').replace("href='/login'", "href='#'")
    page = page.replace('action="/search"', 'action="#" onsubmit="return false"')
    banner = ("<div style='background:#4c6b22;color:#fff;padding:6px 24px;font-size:13px'>"
              "Статический снимок витрины, опубликованный конвейером CI/CD. "
              "Поиск и вход работают в полной версии.</div>")
    return page.replace("<main>", banner + "<main>", 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--out", default="site")
    args = ap.parse_args()
    out, reports = Path(args.out), Path(args.reports)
    if out.exists():
        shutil.rmtree(out)
    (out / "store" / "app").mkdir(parents=True)

    client = TestClient(app)
    (out / "store" / "index.html").write_text(fix_links(client.get("/").text, 1), encoding="utf-8")
    for game in store.list_games():
        page = client.get(f"/app/{game['app_id']}").text
        (out / "store" / "app" / f"{game['app_id']}.html").write_text(fix_links(page, 2), encoding="utf-8")

    links = ['<li><a href="store/index.html">Витрина SteamStore</a> — каталог из '
             f'{len(store.list_games())} игр</li>']
    if (reports / "report.html").exists():
        shutil.copy(reports / "report.html", out / "test-report.html")
        links.append('<li><a href="test-report.html">Отчёт о тестировании (pytest-html)</a></li>')
    if (reports / "htmlcov").exists():
        shutil.copytree(reports / "htmlcov", out / "coverage")
        links.append('<li><a href="coverage/index.html">Отчёт о покрытии кода (coverage.py)</a></li>')

    sha = os.environ.get("GITHUB_SHA", "local")[:7]
    run = os.environ.get("GITHUB_RUN_NUMBER", "—")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    built = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    (out / "index.html").write_text(f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<title>SteamStore — CI/CD</title><style>
body{{font-family:Arial,sans-serif;background:#1b2838;color:#c7d5e0;max-width:760px;margin:40px auto;padding:0 16px}}
a{{color:#66c0f4}} h1{{color:#fff}} .card{{background:#2a475e;padding:16px 20px;border-radius:6px;margin:16px 0}}
td{{padding:4px 16px 4px 0}}</style></head><body>
<h1>SteamStore — результат конвейера CI/CD</h1>
<div class="card"><table>
<tr><td>Версия приложения</td><td><b>{html.escape(VERSION)}</b></td></tr>
<tr><td>Коммит</td><td><code>{sha}</code></td></tr>
<tr><td>Запуск конвейера</td><td>#{run}</td></tr>
<tr><td>Quality Gate</td><td>✅ PASSED</td></tr>
<tr><td>Опубликовано</td><td>{built}</td></tr></table></div>
<div class="card"><ul>{''.join(links)}</ul></div>
<p style="font-size:13px">Конвейер: Git → Build → Test → Analysis → Quality Gate → Deploy.
{f'<a href="https://github.com/{repo}/actions">История запусков</a>' if repo else ''}</p>
<p style="font-size:12px;color:#8f98a0">ПР №14 «CI/CD и непрерывное тестирование», АТОП · Уразов Санжар ИС-46</p>
</body></html>""", encoding="utf-8")
    print("site:", sorted(str(p.relative_to(out)) for p in out.rglob("*.html"))[:6], "...")


if __name__ == "__main__":
    main()
