# skills-agent

Claude Code용 **스킬**과 **서브에이전트**를 모아 둔 저장소입니다. 모든 정의는 `.claude/` 아래에 있고, 이 저장소를 열고 Claude Code를 실행하면 프로젝트 스킬·서브에이전트로 사용할 수 있습니다.

| 이름 | 종류 | 위치 | 하는 일 |
|---|---|---|---|
| `it-news-telegram` | 스킬 | `.claude/skills/it-news-telegram/` | 오늘의 IT 뉴스를 모아 한국어 PDF 보고서와 요약 메시지를 만들고 텔레그램으로 전송 |
| `cardnew` | 스킬 | `.claude/skills/cardnew/` | 주제를 조사·팩트체크해 카드뉴스 PNG 8장(1080x1350) 생성 |
| `card-researcher` | 서브에이전트 | `.claude/agents/card-researcher.md` | 주제를 조사해 사실마다 출처 URL·날짜를 붙여 보고 |
| `card-factchecker` | 서브에이전트 | `.claude/agents/card-factchecker.md` | 문구와 출처 원문을 대조해 문장별로 맞음/틀림/확인불가 판정 |
| `skill-reviewer` | 서브에이전트 | `.claude/agents/skill-reviewer.md` | 스킬을 읽기 전용으로 검토해 문제점과 수정안을 보고 |

## 설치

저장소를 내려받아 그 폴더에서 Claude Code를 실행하면 `.claude/`의 스킬과 서브에이전트가 프로젝트 단위로 자동 인식됩니다. [Claude Code](https://claude.com/claude-code)가 먼저 설치되어 있어야 합니다.

```bash
git clone https://github.com/TomJ829/skills-agent.git
cd skills-agent
claude
```

실행 후 `/agents`로 `skill-reviewer`를, 스킬 목록에서 `it-news-telegram`을 확인할 수 있습니다. 스킬에 필요한 준비물은 아래 [준비물](#준비물)을 참고하세요.

## `it-news-telegram` 스킬

### 하는 일

웹 검색으로 오늘 날짜의 IT 뉴스(AI, 반도체, 빅테크, 보안, 모바일, 스타트업 등, 국내·해외)를 수집하고, 원 매체로 검증해 7~10개를 고른 뒤 두 가지 결과물을 만듭니다.

- **요약 메시지**: 텔레그램에서 바로 훑어보는 핵심 한 줄, 제목 목록(링크), 시사점
- **PDF 보고서**: A4 보고서(헤더, 핵심 한 줄, 한눈에 보기, 분야별 색상 카드, 출처 링크, 시사점)

요청에 따라 동작 범위가 달라집니다.

- 대화로만 답을 원하면 수집·정리 결과를 대화로 답하고, 파일 생성과 전송은 하지 않습니다.
- PDF만 원하면 보고서까지만 만듭니다.
- 전송·텔레그램·브리핑을 요청하면 텔레그램 전송까지 모두 합니다.
- 분명하지 않으면 보고서를 만든 뒤 전송할지 묻습니다.

전송은 되돌리기 어려우므로 전송하기로 정했거나 사용자가 보내라고 답한 경우에만 보냅니다.

### 구성

```
.claude/skills/it-news-telegram/
├── SKILL.md                    # 스킬 지시문
├── references/telegram-setup.md  # 텔레그램 봇 설정과 문제 해결
└── scripts/
    ├── build_report.py         # JSON → PDF + 텔레그램 메시지(HTML)
    ├── send_telegram.py        # 설정 확인, 메시지·파일 전송
    └── get_chat_id.py          # chat_id 확인과 .env 저장
```

### 준비물

- Python 3.10 이상 (스크립트가 표준 라이브러리만 사용하며, `build_report.py`가 `TemporaryDirectory`의 `ignore_cleanup_errors`(3.10에서 추가)를 사용합니다)
- PDF 생성용 Edge 또는 Chrome. 자동으로 찾지 못하면 환경변수 `REPORT_BROWSER`에 Chromium 계열 브라우저 경로를 지정합니다.
- 텔레그램 봇 토큰과 chat_id (아래 참고)

### 텔레그램 설정

자세한 내용은 [`references/telegram-setup.md`](.claude/skills/it-news-telegram/references/telegram-setup.md)에 있습니다. 요약하면 다음과 같습니다.

1. 텔레그램에서 **@BotFather**에게 `/newbot`을 보내 봇을 만들고 **토큰**을 받습니다. 봇 사용자명은 `bot`으로 끝나야 합니다.
2. 만든 봇을 열어 **/start**를 보냅니다. 봇은 먼저 말을 건 사람에게만 메시지를 보낼 수 있습니다.
3. `.claude/skills/it-news-telegram/.env` 파일을 직접 만들어 토큰을 한 줄로 저장합니다.
   ```
   TELEGRAM_BOT_TOKEN=123456789:AAH...
   ```
4. chat_id를 확인해 `.env`에 저장합니다.
   ```bash
   python .claude/skills/it-news-telegram/scripts/get_chat_id.py --save
   ```
   대화가 여러 개 발견되면 저장하지 않으므로, 본인 chat_id를 골라 `--chat-id <chat_id>`를 함께 지정해 다시 실행합니다.
5. 설정을 확인합니다.
   ```bash
   python .claude/skills/it-news-telegram/scripts/send_telegram.py --check
   python .claude/skills/it-news-telegram/scripts/send_telegram.py --text "테스트 메시지"
   ```

환경변수 `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`로 설정해도 되며, 환경변수가 우선합니다.

> **주의**: 토큰은 비밀번호와 같습니다. 대화나 명령줄에 입력하지 말고 편집기로 `.env`에 직접 저장하세요. `.env`는 `.gitignore`에 등록되어 있어 커밋되지 않습니다.

### 사용 예시

Claude Code에서 다음처럼 요청하면 스킬이 사용됩니다(스킬 설명에 적힌 표현 예).

- "오늘 IT 뉴스 텔레그램으로 보내줘"
- "오늘 아침 IT 브리핑"
- "IT 뉴스 PDF로 만들어줘" (전송 없이 PDF만)
- "오늘 IT 뉴스 뭐 있어?" (대화로만 답)
- 텔레그램 봇 토큰, chat_id 설정이 필요할 때 도움 요청

스크립트를 직접 실행할 수도 있습니다. 보고서 데이터(JSON) 형식은 [`SKILL.md`](.claude/skills/it-news-telegram/SKILL.md)의 4단계와 `build_report.py` 상단 설명을 참고하세요.

```bash
# JSON → PDF + 텔레그램 메시지 생성
python .claude/skills/it-news-telegram/scripts/build_report.py reports/it-news-YYYY-MM-DD.json

# 메시지와 PDF 전송 (한 줄이라 bash와 PowerShell 모두에서 동작)
python .claude/skills/it-news-telegram/scripts/send_telegram.py --file reports/it-news-YYYY-MM-DD.message.html --document reports/it-news-YYYY-MM-DD.pdf
```

보고서 파일은 작업 폴더의 `reports/`에 만들어지며 `.gitignore`에 등록되어 있습니다.

## `cardnew` 스킬

### 사용법

```
/cardnew 주제
```

주제를 주지 않으면 먼저 주제를 묻습니다. 진행 순서는 다음과 같습니다.

1. `card-researcher`가 자료를 조사합니다(사실마다 출처 URL과 날짜).
2. 핵심 메시지 1개를 확정합니다.
3. 8장 문구를 씁니다(1장 표지, 2~7장 본문, 8장 정리·출처).
4. `card-factchecker`가 문구와 출처만 받아 원문을 다시 열어 문장별로 맞음/틀림/확인불가를 판정합니다. 틀림·확인불가 문구는 고치거나 빼고 다시 검사하며(최대 2회), 그래도 남으면 그 문장을 통째로 빼기만 해도 되는 경우에만 빼고 만들고 뺀 문장을 알립니다. 고쳐 써야 하면 이미지를 만들지 않고 알립니다.
5. HTML 카드로 디자인하고 6. PNG로 저장합니다.

두 서브에이전트의 도구는 `WebSearch`, `WebFetch`, `Read`로 제한됩니다.

### GitHub 이슈로 만들기

이슈 제목을 `/cardnew 주제`로 써서 열면 워크플로 [`cardnew.yml`](.github/workflows/cardnew.yml)이 카드를 만들어 이슈에 댓글로 올립니다. 독자, 범위, 강조할 점은 이슈 본문에 적습니다.

- 저장소 소유자, 조직 구성원, 협업자가 쓴 이슈에서만 실행됩니다.
- 본문에 `@claude`를 쓰지 마세요. `claude.yml`도 함께 실행됩니다.
- 이슈를 닫았다가 다시 열면 처음부터 다시 만듭니다.
- 이미지는 `cardnews/issue-번호` 브랜치에 저장됩니다. 이 브랜치를 지우면 댓글의 이미지가 보이지 않을 수 있습니다.
- 저장소 시크릿 `CLAUDE_CODE_OAUTH_TOKEN`이 필요합니다. 한글 폰트는 맑은 고딕 대신 Noto Sans CJK를 씁니다.

### 결과물

`reports/cardnew-날짜-주제/`에 `01.png`~`08.png`(1080x1350), `copy.md`(문구), `sources.md`(출처 목록)가 저장됩니다. `reports/`는 `.gitignore`에 등록되어 있습니다.

### 준비물

- Python 3.10 이상(표준 라이브러리만 사용)
- Edge 또는 Chrome. 자동으로 찾지 못하면 환경변수 `REPORT_BROWSER`에 경로를 지정합니다.
- 한글 폰트는 맑은 고딕을 우선 사용하고(Windows 기본), 없으면 Apple SD Gothic Neo, Noto Sans KR 순으로 대체합니다.

렌더링 스크립트만 직접 실행할 수도 있습니다(JSON 형식은 `scripts/render.py` 상단 참고).

```bash
python .claude/skills/cardnew/scripts/render.py reports/cards.json
```

글이 최소 글자 크기에서도 카드를 넘치면 오류를 내고 이번 결과를 저장하지 않습니다(8장이 모두 성공해야 저장).

## `skill-reviewer` 서브에이전트

### 하는 일

Claude Code 스킬(`SKILL.md`와 딸린 스크립트·참고 문서)을 **읽기 전용**(`Read`, `Grep`, `Glob` 도구만 사용)으로 검토하고, 파일은 수정하지 않은 채 문제점과 수정안을 한국어로 보고합니다. 다음을 살핍니다.

- 트리거(frontmatter): 형식, `name`, `description`의 적절성
- 지시의 품질: 순서·입력·결과물·완료 기준, 실패 시 대처
- 파일과 스크립트: 문서가 가리키는 파일의 존재, 문서와 코드의 일치, 환경 의존성
- 안전성: 토큰 등 비밀 노출(값은 보고서에 옮기지 않고 위치만 알림), 되돌리기 어려운 동작

문제는 **심각 / 개선 / 사소**로 분류하며, 보고서는 총평, 발견한 문제, 트리거 점검, 확인하지 못한 것 순서로 구성됩니다. 스크립트를 실행하지는 않습니다.

스킬을 새로 만들거나 직접 고치는 작업, 일반 코드 리뷰에는 사용하지 않습니다.

### 사용 예시

- "스킬 검토해줘"
- "it-news-telegram 스킬 리뷰해줘"
- "SKILL.md 봐줘"
- "이 스킬이 왜 자동으로 안 불려?"

경로나 이름을 주면 그 스킬만, 주지 않으면 `.claude/skills/*/SKILL.md` 전체를 검토합니다. `~/.claude/skills/`의 개인 스킬은 요청했을 때만 검토합니다.

## 자동 검토 (`main` 푸시)

`main` 브랜치에 푸시하면 GitHub Actions 워크플로 [`review.yml`](.github/workflows/review.yml)("스킬·서브에이전트 검토")이 실행됩니다. `.claude/**` 또는 `.github/**`가 바뀐 푸시에서 실행되며, 수동 실행(`workflow_dispatch`)도 가능합니다. 두 단계로 이루어져 있습니다.

1. **규칙 검사** (`validate`): [`.github/scripts/validate.py`](.github/scripts/validate.py)가 다음을 확인합니다.
   - 스킬·서브에이전트 frontmatter 형식, `name` 규칙과 파일/폴더 이름 일치, `description` 1024자 이내
   - 스킬 문서가 가리키는 `scripts/`, `references/`, `assets/` 파일의 존재
   - 토큰(텔레그램 봇, GitHub, Anthropic)으로 보이는 값과 커밋된 `.env` 파일 (값은 로그에 출력하지 않음)

   이어서 `ruff`로 Python 구문·정의 오류를 검사합니다.
2. **Claude 검토** (`claude-review`): 규칙 검사를 통과하면 `skill-reviewer` 서브에이전트가 [`.github/review-prompt.md`](.github/review-prompt.md)의 지시에 따라 모든 스킬과 서브에이전트를 읽기 전용으로 검토합니다. 결과 보고서는 [`publish_review.py`](.github/scripts/publish_review.py)가 워크플로 실행의 Job Summary에 게시하고, "심각"으로 분류된 문제가 하나라도 있으면(또는 보고서에 `CRITICAL_COUNT` 줄이 없으면) 실행이 실패합니다.

Claude 검토에는 저장소 시크릿 `CLAUDE_CODE_OAUTH_TOKEN`이 필요하며(`claude setup-token`으로 생성), 없으면 이 단계는 오류로 실패합니다.

로컬에서 규칙 검사만 돌려 보려면 저장소 루트에서 실행합니다.

```bash
pip install pyyaml
python .github/scripts/validate.py
```
