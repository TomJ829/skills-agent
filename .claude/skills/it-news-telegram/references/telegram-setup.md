# 텔레그램 봇 설정 가이드

사용자에게 아래 순서를 안내한다. 토큰은 비밀번호와 같으니 대화나 명령줄에 넣지 말고(`!` 명령 포함) 사용자가 직접 `.env` 에 저장하게 한다. 이미 대화에 붙여넣었다면 BotFather 의 `/revoke` 로 재발급하도록 권한다.

## 1. 봇 만들기
1. 텔레그램에서 **@BotFather** 검색 → 대화 시작
2. `/newbot` 입력
3. 봇 표시 이름 입력 (예: `내 IT 뉴스`)
4. 봇 사용자명 입력 — 반드시 `bot` 으로 끝나야 함 (예: `my_itnews_bot`)
5. BotFather 가 주는 **토큰** (`123456789:AAH...` 형태) 을 복사

## 2. 봇에게 말 걸기
방금 만든 봇을 텔레그램에서 검색해 열고 **/start** 를 보낸다.
봇은 먼저 말을 건 사람에게만 메시지를 보낼 수 있다.

## 3. 토큰 저장 + chat_id 확인
메모장 등으로 `.claude/skills/it-news-telegram/.env` 파일을 만들고 토큰을 한 줄로 저장한다. (메모장은 "파일 형식: 모든 파일" 로 저장해야 `.env.txt` 가 되지 않는다.)
```
TELEGRAM_BOT_TOKEN=123456789:AAH...
```

그다음 작업 폴더에서 토큰 없이 실행한다:

```bash
python .claude/skills/it-news-telegram/scripts/get_chat_id.py --save
```

봇에게 말을 건 대화가 `chat_id=... type=... name=...` 으로 출력되고, 하나뿐이면 `.env` 에 저장된다. 출력된 이름이 본인이 맞는지 사용자에게 확인한다.
대화가 여러 개면 저장하지 않는다. 사용자가 본인 것을 고르면 다시 실행한다:

```bash
python .claude/skills/it-news-telegram/scripts/get_chat_id.py --save --chat-id <chat_id>
```

완성된 `.env` 의 형태:
```
TELEGRAM_BOT_TOKEN=123456789:AAH...
TELEGRAM_CHAT_ID=987654321
```
(환경변수 `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` 로 설정해도 된다. 환경변수가 우선.)

## 4. 확인
```bash
python .claude/skills/it-news-telegram/scripts/send_telegram.py --check
python .claude/skills/it-news-telegram/scripts/send_telegram.py --text "테스트 메시지"
```

## 주의
`.env` 에는 토큰이 들어 있으므로 git 에 올리지 않는다 (`.gitignore` 에 `.env` 추가).

## 문제 해결
| 메시지 | 원인 / 해결 |
|---|---|
| `NOT CONFIGURED` | 토큰 또는 chat_id 미설정 → 1~3단계 |
| `BAD TOKEN: malformed` | `.env` 의 토큰 줄에 공백·주석 등이 섞임 → 토큰만 남기고 저장 |
| `BAD TOKEN: Unauthorized` | 토큰 오타, 또는 BotFather 에서 토큰 재발급됨 |
| `BAD CHAT_ID: chat not found` | 봇에게 /start 를 안 보냄, 또는 chat_id 오타 |
| `No messages found` (get_chat_id) | 봇에게 메시지를 보낸 뒤 다시 실행 |
| `Error: Conflict: ... webhook is active` (get_chat_id) | 웹훅이 설정된 봇 → 웹훅을 해제하거나 새 봇 사용 |
| `Multiple chats found` (get_chat_id) | 본인 chat_id 를 골라 `--chat-id` 로 지정 → 3단계 |
| `Forbidden: bot was blocked by the user` | 텔레그램에서 봇 차단 해제 후 /start |
| `NETWORK ERROR`, `network error` | 인터넷/방화벽 확인 (api.telegram.org 접근 가능해야 함) |
