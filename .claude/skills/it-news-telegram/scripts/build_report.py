"""Build the IT news report (PDF + Telegram message) from a JSON file.

Usage:
    python build_report.py reports/it-news-2026-12-22.json

Input JSON:
{
  "date": "2026-12-22",
  "weekday": "화",
  "headline": "오늘 가장 중요한 흐름 한 문장",
  "items": [
    {"category": "AI", "title": "...", "summary": "2~3문장",
     "sources": [{"name": "매체명", "url": "https://..."}]}
  ],
  "insight": "오늘의 시사점 2~3문장"
}

Outputs (next to the JSON):
    <name>.pdf          readable A4 report (rendered with Edge/Chrome headless)
    <name>.message.html Telegram HTML summary message
Plain text only in the JSON: this script escapes everything itself.
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CATEGORY_COLORS = {
    "AI": "#6d28d9", "반도체": "#0369a1", "빅테크": "#1d4ed8", "보안": "#b91c1c",
    "모바일": "#0f766e", "스타트업": "#c2410c", "투자": "#a16207", "정책": "#4338ca",
    "게임": "#be185d", "클라우드": "#0e7490", "가전": "#15803d", "통신": "#7c3aed",
}
DEFAULT_COLOR = "#475569"

BROWSER_CANDIDATES = [
    os.environ.get("REPORT_BROWSER", ""),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "",
    shutil.which("msedge") or "", shutil.which("chrome") or "",
]

CSS = """
@page { size: A4; margin: 14mm 14mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif;
       color: #1e293b; font-size: 10.5pt; line-height: 1.65; margin: 0;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
a { color: #2563eb; text-decoration: none; }
.header { background: linear-gradient(135deg, #0f172a, #1e3a8a); color: #fff;
          border-radius: 10px; padding: 18px 22px; }
.header .kicker { font-size: 9pt; letter-spacing: .12em; opacity: .75; }
.header h1 { margin: 2px 0 0; font-size: 22pt; letter-spacing: -.02em; }
.header .date { font-size: 11pt; opacity: .9; margin-top: 2px; }
.headline { margin: 14px 0 10px; border-left: 5px solid #f97316; background: #fff7ed;
            padding: 10px 14px; border-radius: 0 8px 8px 0; }
.label { font-size: 8.5pt; font-weight: 700; letter-spacing: .08em; color: #9a3412; }
.headline p { margin: 2px 0 0; font-size: 11.5pt; font-weight: 700; color: #431407; }
.toc { border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; margin-bottom: 14px; }
.toc .label { color: #334155; }
.toc ol { margin: 4px 0 0; padding-left: 20px; }
.toc li { margin: 1px 0; font-size: 10pt; }
.chip { display: inline-block; color: #fff; font-size: 8pt; font-weight: 700;
        padding: 1px 8px; border-radius: 999px; vertical-align: 1px; margin-right: 6px; }
.item { break-inside: avoid; border: 1px solid #e2e8f0; border-left-width: 5px;
        border-radius: 8px; padding: 10px 14px; margin-bottom: 10px; }
.item h2 { font-size: 12pt; margin: 0 0 4px; line-height: 1.45; }
.item .num { color: #94a3b8; margin-right: 4px; }
.item p { margin: 0; }
.sources { margin-top: 6px; font-size: 8.5pt; color: #64748b; word-break: break-all; }
.insight { break-inside: avoid; background: #f1f5f9; border-radius: 8px;
           padding: 12px 16px; margin-top: 14px; }
.insight .label { color: #0f172a; }
.insight p { margin: 4px 0 0; }
.footer { margin-top: 14px; font-size: 8pt; color: #94a3b8; text-align: right; }
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def color(cat):
    return CATEGORY_COLORS.get(cat, DEFAULT_COLOR)


def build_pdf_html(r):
    date_txt = f"{r['date'].replace('-', '.')} ({r.get('weekday', '')})"
    toc = "".join(
        f'<li><span class="chip" style="background:{color(it.get("category"))}">{esc(it.get("category"))}</span>{esc(it["title"])}</li>'
        for it in r["items"]
    )
    items = []
    for i, it in enumerate(r["items"], 1):
        c = color(it.get("category"))
        srcs = " · ".join(
            f'<a href="{esc(s["url"])}">{esc(s.get("name") or s["url"])}</a>' for s in it.get("sources", [])
        )
        items.append(
            f'<div class="item" style="border-left-color:{c}">'
            f'<h2><span class="num">{i:02d}</span><span class="chip" style="background:{c}">{esc(it.get("category"))}</span>{esc(it["title"])}</h2>'
            f'<p>{esc(it["summary"])}</p>'
            f'<div class="sources">출처: {srcs}</div></div>'
        )
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<title>오늘의 IT 뉴스 {esc(r['date'])}</title><style>{CSS}</style></head><body>
<div class="header"><div class="kicker">DAILY IT BRIEFING</div><h1>오늘의 IT 뉴스</h1><div class="date">{esc(date_txt)}</div></div>
<div class="headline"><div class="label">🔥 핵심 한 줄</div><p>{esc(r['headline'])}</p></div>
<div class="toc"><div class="label">한눈에 보기 · {len(r['items'])}건</div><ol>{toc}</ol></div>
{''.join(items)}
<div class="insight"><div class="label">💡 오늘의 시사점</div><p>{esc(r['insight'])}</p></div>
<div class="footer">웹 검색 기반 자동 생성 보고서 · {esc(r['date'])}</div>
</body></html>"""


def build_message(r, has_pdf=True):
    date_txt = f"{r['date'].replace('-', '.')} ({r.get('weekday', '')})"
    lines = [f"📰 <b>오늘의 IT 뉴스</b> | {esc(date_txt)}", "",
             "<b>🔥 핵심 한 줄</b>", esc(r["headline"]), ""]
    for i, it in enumerate(r["items"], 1):
        title = esc(it["title"])
        srcs = it.get("sources") or []
        if srcs:
            title = f'<a href="{esc(srcs[0]["url"])}">{title}</a>'
        lines.append(f"{i}. [{esc(it.get('category'))}] {title}")
    lines += ["", "━━━━━━━━━━", "💡 <b>오늘의 시사점</b>", esc(r["insight"])]
    if has_pdf:
        lines += ["", "📎 자세한 내용은 첨부 PDF 참고"]
    return "\n".join(lines)


RENDER_TIMEOUT = 120  # seconds


def find_browser():
    for p in BROWSER_CANDIDATES:
        if p and Path(p).exists():
            return p
    return None


def render_pdf(html_path, pdf_path):
    browser = find_browser()
    if not browser:
        print("No Edge/Chrome found; set REPORT_BROWSER to a Chromium browser path. PDF skipped.")
        return False
    # Browser child processes may still hold profile files on Windows.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run",
               f"--user-data-dir={profile}", "--no-pdf-header-footer",
               "--print-to-pdf-no-header", f"--print-to-pdf={pdf_path.resolve()}",
               html_path.resolve().as_uri()]
        # Log to a file, not a pipe: child processes keeping a pipe open would
        # block run() even after the timeout.
        log = Path(profile) / "stderr.log"
        try:
            with log.open("wb") as err:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=err, timeout=RENDER_TIMEOUT)
        except subprocess.TimeoutExpired:
            print(f"PDF rendering timed out after {RENDER_TIMEOUT}s ({Path(browser).name})")
            return False
        errors = log.read_bytes().decode("utf-8", "replace")
    ok = pdf_path.exists() and pdf_path.stat().st_size > 0
    if not ok:
        print(f"PDF rendering failed ({Path(browser).name})")
        print(errors[-800:])
    return ok


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    src = Path(sys.argv[1])
    r = json.loads(src.read_text(encoding="utf-8-sig"))
    for key in ("date", "headline", "items", "insight"):
        if not r.get(key):
            print(f"JSON is missing '{key}'")
            sys.exit(1)

    base = src.with_suffix("")
    page = base.with_suffix(".print.html")
    pdf = base.with_suffix(".pdf")
    msg = Path(f"{base}.message.html")

    page.write_text(build_pdf_html(r), encoding="utf-8")
    msg.unlink(missing_ok=True)  # never leave an old message to be sent by mistake
    try:
        pdf.unlink(missing_ok=True)
    except PermissionError:
        print(f"PDF is open in another program: {pdf}. Close it and run again.")
        sys.exit(1)
    ok = render_pdf(page, pdf)
    msg.write_text(build_message(r, has_pdf=ok), encoding="utf-8")
    print(f"message: {msg} ({len(msg.read_text(encoding='utf-8'))} chars)")
    print(f"pdf:     {pdf if ok else 'FAILED'}")
    print(f"page:    {page}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
