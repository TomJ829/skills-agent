"""Rule checks for .claude/skills and .claude/agents.

Run from the repository root:
    pip install pyyaml
    python .github/scripts/validate.py
Exits 1 if any check fails. In GitHub Actions, errors appear as annotations.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
BUNDLED = re.compile(r"\b(?:scripts|references|assets)/[\w./-]*\w\.\w+")
SECRETS = {
    "Telegram bot token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}(?![A-Za-z0-9_-])"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{40,})"),
    "Anthropic key": re.compile(r"\bsk-ant-[\w-]{20,}"),
}
errors = 0

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")


def error(path, message, line=1):
    global errors
    errors += 1
    path = Path(path).as_posix()
    message = message.replace("\n", " ")
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::error file={path},line={line}::{message}")
    else:
        print(f"ERROR {path}:{line} {message}")


def check_frontmatter(path, expected_name):
    text = path.read_text(encoding="utf-8-sig")
    m = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)(.*)", text, re.S)
    if not m:
        return error(path, "frontmatter가 없거나 '---'로 닫히지 않았습니다.")
    try:
        meta = yaml.safe_load(m[1])
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        return error(path, f"frontmatter YAML 오류: {getattr(e, 'problem', e)}", mark.line + 2 if mark else 1)
    if not isinstance(meta, dict):
        return error(path, "frontmatter는 'key: value' 형식이어야 합니다.")

    name = meta.get("name")
    if not isinstance(name, str) or len(name) > 64 or not NAME.fullmatch(name):
        error(path, f"name은 소문자·숫자·하이픈으로 64자 이내여야 합니다: {name!r}")
    elif name != expected_name:
        error(path, f"name({name})이 폴더/파일 이름({expected_name})과 다릅니다.")

    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        error(path, "description이 비어 있습니다.")
    elif len(desc) > 1024:
        error(path, f"description이 1024자를 넘습니다({len(desc)}자).")
    if not m[2].strip():
        error(path, "본문이 비어 있습니다.")


def check_skill(folder):
    skill = folder / "SKILL.md"
    if not skill.is_file():
        return error(folder, "SKILL.md가 없습니다.")
    check_frontmatter(skill, folder.name)
    for doc in folder.rglob("*.md"):
        for no, line in enumerate(doc.read_text(encoding="utf-8-sig").splitlines(), 1):
            for ref in BUNDLED.findall(line):
                if not (folder / ref).is_file():
                    error(doc, f"문서가 가리키는 파일이 없습니다: {ref}", no)


def check_secrets():
    out = subprocess.run(["git", "ls-files", "-coz", "--exclude-standard"], capture_output=True, check=True)
    for name in filter(None, out.stdout.decode("utf-8").split("\0")):
        path = Path(name)
        if path.name == ".env":
            error(path, ".env 파일은 커밋하면 안 됩니다.")
        if not path.is_file():
            continue
        for no, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            for kind, pattern in SECRETS.items():
                if pattern.search(line):  # never print the value: logs are public
                    error(path, f"{kind}으로 보이는 값이 있습니다. 즉시 폐기하고 재발급하세요.", no)


def main():
    skills = sorted(p for p in Path(".claude/skills").glob("*") if p.is_dir())
    agents = sorted(Path(".claude/agents").rglob("*.md"))
    if not skills and not agents:
        error(".claude", "검사할 스킬이나 서브에이전트가 없습니다.")
    for folder in skills:
        check_skill(folder)
    for agent in agents:
        check_frontmatter(agent, agent.stem)
    check_secrets()
    print(f"스킬 {len(skills)}개, 서브에이전트 {len(agents)}개 검사: 오류 {errors}개")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
