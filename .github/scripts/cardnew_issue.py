"""Helpers for .github/workflows/cardnew.yml.

    python cardnew_issue.py collect <execution_file> <out>  # reports/cardnew-* and Claude's report -> <out>
    python cardnew_issue.py check <out>                     # exit 0 if all 8 cards and both texts are there
    python cardnew_issue.py comment <out> <comment.md>      # write the issue comment (env: IMAGE_BASE, RUN_URL)
"""
import json
import os
import shutil
import sys
from pathlib import Path

CARDS = [f"{i:02d}.png" for i in range(1, 9)]
TEXTS = ["copy.md", "sources.md"]
MAX_TEXT = 15000  # per section; GitHub rejects comments over 65536 characters

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")


def final_report(execution_file):
    """Claude's last message, or "" if the run ended without one."""
    try:
        log = json.loads(Path(execution_file).read_text(encoding="utf-8"))
        results = [e for e in log if e.get("type") == "result"]
        return (results[-1].get("result") or "") if results else ""
    except (OSError, ValueError, AttributeError) as e:
        print(f"실행 기록을 읽지 못했습니다: {type(e).__name__}")
        return ""


def collect(execution_file, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(final_report(execution_file), encoding="utf-8")
    folders = sorted((p for p in Path("reports").glob("cardnew-*") if p.is_dir()), key=lambda p: p.stat().st_mtime)
    if not folders:
        print("만들어진 카드가 없습니다.")
        return
    for name in CARDS + TEXTS:
        if (folders[-1] / name).is_file():
            shutil.copyfile(folders[-1] / name, out / name)


def complete(out):
    return (all((out / n).is_file() for n in CARDS + TEXTS)
            and all((out / n).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for n in CARDS))


def read(path):
    text = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT] + "\n\n(이하 생략)"
    return text.replace("@", "@\u200b")  # never notify people named in the text


def comment(out, target):
    run_url, base = os.environ["RUN_URL"], os.environ.get("IMAGE_BASE", "")
    report = read(out / "report.md")
    parts = []
    if complete(out) and base:
        parts.append("## 카드뉴스 8장을 만들었습니다")
        cells = [f'<a href="{base}/{n}"><img src="{base}/{n}" width="200" alt="{i}장"></a>' for i, n in enumerate(CARDS, 1)]
        parts += [" ".join(cells[:4]), " ".join(cells[4:]), report]
        for title, name in (("문구 보기", TEXTS[0]), ("출처 보기", TEXTS[1])):
            parts.append(f"<details><summary>{title}</summary>\n\n{read(out / name)}\n\n</details>")
        parts.append(f"이미지를 누르면 원본(1080x1350)이 열립니다. 한꺼번에 받으려면 [실행 화면]({run_url})의 Artifacts에서 `cardnew`를 내려받으세요.")
    else:
        parts += ["## 카드뉴스를 만들지 못했습니다", report or "Claude의 보고가 없습니다. 실행 기록을 확인하세요.",
                  f"[실행 화면]({run_url}) · 이슈를 닫았다가 다시 열면 다시 만듭니다."]
    target.write_text("\n\n".join(p for p in parts if p) + "\n", encoding="utf-8")


def main():
    match sys.argv[1:]:
        case ["collect", execution_file, out]:
            collect(execution_file, Path(out))
        case ["check", out]:
            sys.exit(0 if complete(Path(out)) else 1)
        case ["comment", out, target]:
            comment(Path(out), Path(target))
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main()
