"""Publish Claude's review from the action's execution log.

Usage: python publish_review.py <execution_file>
Writes the report to the job summary (or stdout when run locally).
Exits 1 if there are critical findings or the count line is missing.
"""
import json
import os
import re
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")

messages = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
results = [m for m in messages if m.get("type") == "result"]
report = (results[-1].get("result") or "").strip() if results else ""
if not report:
    sys.exit("::error::Claude의 검토 보고서가 비어 있습니다.")

counts = re.findall(r"^\W*CRITICAL_COUNT\W*(\d+)\W*$", report, re.M)
body = re.sub(r"^\W*CRITICAL_COUNT.*$", "", report, flags=re.M).strip()
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as f:
        f.write(body + "\n")
else:
    print(body)

if not counts:
    sys.exit("::error::보고서에 CRITICAL_COUNT 줄이 없어 심각한 문제 수를 알 수 없습니다. Summary의 보고서를 확인하세요.")
if int(counts[-1]):
    sys.exit(f"::error::심각한 문제 {counts[-1]}개를 찾았습니다. Summary의 보고서를 확인하세요.")
print("심각한 문제가 없습니다.")
