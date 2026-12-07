# kakao-cli-win (64비트 카카오톡 지원 포크)

Windows PC 카카오톡의 로컬 대화 DB를 복호화해서, 내 PC 안에서 대화방·메시지를 조회하고 내보내는 도구입니다.
[is-theo/kakao-cli-win](https://github.com/is-theo/kakao-cli-win)(MIT)의 포크로, 2026년 64비트 카카오톡(`KakaoTalkUI.exe`)에서 동작하도록 고쳤습니다.

모든 작업은 사용자의 PC 안에서만 이뤄집니다. 대화를 외부 서버로 보내지 않고, 복구한 열쇠와 복호화 결과는 `data/` 폴더(git 제외)에만 저장합니다.
본인이 소유하거나 접근 권한이 있는 데이터에만 쓰세요(아래 「이용 안내」).

## 빠른 시작

### 1. 준비

- Windows 10/11
- **최신 64비트 카카오톡**에 로그인하고 **잠금을 풀어 둔** 상태
- Python 3.10 이상

### 2. 설치

```powershell
git clone https://github.com/somegee/kakao-cli-win.git
cd kakao-cli-win
python -m venv .venv
.venv\Scripts\pip install cryptography
```

이후 명령은 이 폴더에서 `.venv\Scripts\python`으로 실행합니다(아래 예시는 `python`으로 줄여 씀).

### 3. 쓰는 법

**A. 화면으로 (추천)** - 방 고르기 → 수집 → 기간·대화 확인 → 결과 내보내기

```powershell
python -m kwin v2serve
```

브라우저가 `http://127.0.0.1:<포트>/?t=<비밀값>`으로 열립니다. 방을 고르고 [수집 단계로]를 누른 뒤,
카카오톡에서 그 방 창을 열면 자동으로 수집합니다. 끝나면 대화 기간을 고르고 JSON·CSV·텍스트로 내보냅니다. Ctrl+C로 끕니다.

**B. 파일로 보기** - 이미 수집한 방만 볼 때

```powershell
python -m kwin v2view      # data\output\<user>\viewer.html 생성
```

**C. 명령으로만**

```powershell
python -m kwin v2recover   # 열어 둔 방의 DB 열쇠를 메모리에서 찾기(쌓임)
python -m kwin v2sync      # 복호화 + messages_v2.sqlite로 통합
python -m kwin v2rooms     # 방 목록
python -m kwin v2chat 3    # 3번 방(또는 chatId) 대화
```

에이전트(Claude Code 등)에게 맡길 때 쓸 프롬프트는 [`examples/agent-prompts.md`](examples/agent-prompts.md)에 있습니다(방 리스트업 → 방별 기간 수집).

가짜 데이터로 화면 흐름만 먼저 보려면 [`examples/room-picker/demo.html`](examples/room-picker/)을 여세요.

## 명령 한눈에

| 명령 | 하는 일 |
|---|---|
| `v2serve` | 방 고르기·수집·기간·내보내기 화면을 127.0.0.1 서버로 열기(비밀값 필요) |
| `v2view` | 같은 화면을 HTML 파일로 만들기(수집 단계 없음) |
| `v2recover` | 카카오톡 메모리에서 DB 열쇠 찾기. `--max-region-mb`로 읽기 한도 조절 |
| `v2sync` | `v2decrypt` + `v2collect`: 복호화하고 하나의 DB로 통합 |
| `v2all` | `v2recover` + `v2sync` 한 번에 |
| `v2status` | 사용자 폴더·열쇠·DB 상태 확인 |
| `v2rooms` / `v2chat` / `v2members` / `v2recent` | 방 목록 / 대화 / 참여자 / 최근 대화 |

명령마다 `-h`로 옵션을 볼 수 있습니다. 옛 32비트 클라이언트용 명령(`recover`, `decrypt`, `collect` 등)도 남아 있습니다.

## 결과물 위치

```text
data\output\v2_keys.json                      # 찾은 열쇠(누적)
data\output\<user>\v2_decrypted\*.sqlite     # 복호화한 원본 DB
data\output\<user>\messages_v2.sqlite        # 통합 DB: messages, rooms, room_members, contacts
data\output\<user>\viewer.html               # v2view 결과
data\output\<user>\exports\                  # v2serve에서 [PC에 저장]한 파일
```

출력 폴더는 환경변수 `KAKAO_WIN_OUT`으로 바꿀 수 있습니다. 이 폴더들은 실제 대화와 열쇠가 들어 있으니 외부에 올리지 마세요.

## 필요한 카카오톡 버전

- `%LOCALAPPDATA%\Programs\Kakao\KakaoTalk\bin\KakaoTalkUI.exe`로 실행되는 **최신 64비트 카카오톡**에 로그인한 상태여야 합니다.
  수집은 이 프로세스의 메모리에서만 열쇠를 찾습니다(데이터 폴더가 `Kakao\Talk\users`이면 `KakaoTalkUI.exe`만 읽음).
- 업데이트 직후에는 구버전(`C:\Program Files (x86)\Kakao\KakaoTalk\KakaoTalk.exe`)이 트레이에 남아 있을 수 있습니다.
  구버전은 수집에 쓰이지 않으니 트레이 아이콘에서 종료해 두면 헷갈리지 않습니다.
- 카카오톡이 잠금 상태면 열쇠가 거의 나오지 않습니다. 잠금을 풀고, 가져올 방의 창을 열어 두세요.

동작 확인: KakaoTalk `26.10.0.492` (KakaoTalkUI, x64).

## 수집 한계

- 열쇠는 **지금 카카오톡이 열어 둔 방**의 것만 메모리에 있습니다. 방 창을 열어야 그 방을 가져올 수 있습니다(열쇠는 쌓이므로 한 번 가져온 방은 다시 열 필요 없음).
- 오픈 1:1은 「오픈프로필」 창만으로는 안 되고, 그 안에서 대화를 눌러 **1:1 채팅 창**을 열어야 합니다.
- `v2recover`는 **1024MB 이하 메모리 영역**만 읽습니다(`--max-region-mb`, 기본 1024). 큰 방을 많이 불러오면 열쇠가 있는 힙 영역이 커지는데,
  예전 기본값 128MB에서는 이 영역을 건너뛰어 "DB는 열렸는데 열쇠가 안 나오는" 일이 있었습니다.
  - **이 한계에 걸렸는지 보는 법:** `v2recover` 출력의 `codec contexts: N, candidate keys: M`에서 M이 N보다 훨씬 작으면(예: 36개 중 2개) 큰 영역을 건너뛴 것입니다.
  - **한도 올리기:** CLI는 `python -m kwin v2recover --max-region-mb 4096`, 화면(`v2serve`)은 환경변수로 켭니다.
    ```
    # Git Bash
    KAKAO_MAX_REGION_MB=4096 python -m kwin v2serve
    # PowerShell
    $env:KAKAO_MAX_REGION_MB=4096; python -m kwin v2serve
    ```
    `KAKAO_MAX_REGION_MB`는 `v2recover`·`v2all`의 기본값도 바꿉니다. 한도를 올리면 그만큼 메모리를 더 읽어 느려지고 RAM을 더 씁니다.
  - 그래도 안 나오면 카카오톡을 완전히 껐다 켜서(트레이 종료) 힙을 줄인 뒤, 가져올 방만 열고 다시 수집하세요.
- 가져올 수 있는 대화는 **PC 카카오톡에 내려받아진 범위**까지입니다. 폰에만 있고 PC에 없는 옛 대화는 나오지 않습니다.
- 수집 화면의 창 감지는 창 제목으로 방을 찾으므로, **이름이 같은 방 두 개**는 구별하지 못합니다. 이름 없는 단톡방은 카카오톡 창 제목과 표기가 달라 못 찾을 수 있으니 [그래도 수집]을 쓰세요.

## 이 포크에서 바뀐 점

- `KakaoTalkUI.exe` 프로세스 인식 — `kwin/memkey.py`
- 새 데이터 경로 `%LOCALAPPDATA%\Kakao\Talk\users` 자동 탐색 — `kwin/deviceinfo.py`
- 64비트 포인터 기준 SQLCipher raw key 추출 — `kwin/cli.py`
  - 원인: 64비트 빌드는 포인터가 8바이트인데 원본은 4바이트로 읽어 키 포인터가 깨졌습니다.
  - 경로: `codec_ctx +96 / +104` (read/write cipher_ctx) → `cipher_ctx +8` (32바이트 키 포인터)

- WAL(`*.edb-wal`)에 남은 최근 변경까지 복호화 — `kwin/sqlcipher_v4.py`
- 데이터 폴더에 맞는 클라이언트 프로세스만 읽기, 메모리 영역 읽기 한도 128MB → 1024MB — `kwin/cli.py`, `kwin/memkey.py`

기존 32비트 클라이언트(`KakaoTalk.exe`)용 경로도 남아 있습니다(데이터 폴더가 `Kakao\KakaoTalk\users`이면 그쪽을 읽음).

### 연락처·방 이름

64비트 빌드는 연락처 DB가 `talkUser.sqlite`(`TalkUser` + `Profiles`)로 이름·스키마가 바뀌었습니다.
`Profiles`에서 이름을 읽어 `contacts`, 메시지 `authorName`, 이름을 정하지 않은 방의 제목
(`titleDisplayMembers`의 ID 목록 → 멤버 이름)을 채웁니다. 친구에게 내가 저장한 이름
(`detail.friend_detail.friend_nickname`)을 먼저 쓰고, 없으면 상대가 정한 닉네임을 씁니다.
나간 사람처럼 `Profiles`에 없는 사용자는 ID로 남습니다.

### 방 고르기 화면

- `python -m kwin v2view`: 방 목록 → 방 선택 → 방별 수집 기간 → 결과 JSON 화면을 `data/<user>/viewer.html`로 만듭니다(파일로 열기).
- `python -m kwin v2serve`: 같은 화면을 `127.0.0.1` 서버로 열고 **수집 단계**를 더합니다. 고른 방마다 카카오톡 창이 열렸는지
  실시간으로 보여 주고(창 제목으로 확인), 열린 방은 한 번의 `v2recover` → `v2sync`로 묶어 자동 수집합니다. 수집 중 누른 재시도는
  대기열에 들어가고, 열쇠를 못 찾으면 15초 뒤 2번까지 자동으로 다시 찾습니다. 실행할 때마다 만드는 비밀값이 주소에 붙고,
  비밀값·Host·Origin이 맞지 않는 요청은 거절합니다. 쓸 때만 켜고 Ctrl+C로 끕니다.
- 마지막 단계에서 JSON·CSV(엑셀)·텍스트로 내려받거나 복사할 수 있고, `v2serve`에서는 `data/<user>/exports/`에 저장도 됩니다.
- 두 방식 모두 실제 대화가 들어가므로 화면·파일을 외부에 올리지 마세요.
- 흐름 전체와 결과 형식, API는 예시 템플릿 [`examples/room-picker/`](examples/room-picker/)에 있습니다(가짜 데이터 `demo.html`).

## 원본 웹 UI와 로컬 API (`backend/server.py`)

> ⚠️ 원본 저장소의 웹 UI·API 서버입니다. **인증이 없어서** 같은 PC의 다른 프로그램이나 웹페이지가 대화 조회·열쇠 추출을 호출할 수 있습니다.
> 이 포크에서는 위의 `v2serve`(비밀값·Host·Origin 검사)를 쓰기를 권합니다. 아래는 원본 설명을 그대로 둔 것입니다.

### 무엇을 할 수 있나

```text
KakaoTalk PC 로그인
→ 실행 중인 KakaoTalk 메모리에서 DB 키 복구
→ 로컬 chatLogs DB 복호화
→ messages_v2.sqlite로 통합
→ 대화방/유저/멤버 매핑
→ 웹 UI에서 대화방 확인
→ 로컬 API로 대화방/기간별 메시지 조회
→ LLM 요약/분류/자동화에 활용
```

즉, “본인 PC의 KakaoTalk 대화 데이터를 로컬 API처럼 쓰는 도구”입니다.

### 처음 실행

공유받은 사람은 아래 순서대로 실행합니다.

```powershell
cd kakao-cli-win
cd web
npm.cmd install
npm.cmd run build
cd ..
python backend\server.py --port 8780
```

브라우저에서 엽니다.

```text
http://127.0.0.1:8780/
```

PowerShell에서 `npm` 실행이 막히면 `npm.cmd`를 사용하세요.

### 처음 사용자 흐름

처음에는 아직 `v2_keys.json`과 `messages_v2.sqlite`가 없으므로 대화방 목록이 비어 있는 것이 정상입니다.

1. KakaoTalk PC에 로그인합니다.
2. 수집하고 싶은 대화방 몇 개를 직접 열어둡니다.
3. 웹에서 `키 찾기 + 최신화` 버튼을 누릅니다.
4. 성공하면 대화방 목록이 표시됩니다.

`키 찾기 + 최신화`는 내부적으로 아래 명령을 순서대로 실행합니다.

```powershell
python -m kwin v2recover
python -m kwin v2sync
```

성공하면 아래 파일이 생성됩니다.

```text
data\output\v2_keys.json
data\output\<user-folder>\messages_v2.sqlite
```

### 버튼 구분

#### 키 찾기 + 최신화

처음 실행하거나 새 대화방의 DB 키가 없을 때 사용합니다.

```powershell
python -m kwin v2recover
python -m kwin v2sync
```

#### 대화 최신화

이미 복구된 키가 있을 때 빠르게 다시 수집합니다.

```powershell
python -m kwin v2sync
```

키가 없는 완전 초기 상태에서는 `대화 최신화`만으로는 실패할 수 있습니다. 그럴 때는 `키 찾기 + 최신화`를 먼저 사용하세요.

### 로컬 API 빠른 시작

기본 주소:

```text
http://127.0.0.1:8780
```

상태 확인:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/status"
```

처음 키 복구 + 복호화 + 수집:

```powershell
Invoke-RestMethod -Method Post "http://127.0.0.1:8780/api/recover-sync"
```

대화방 목록:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms?limit=50"
```

대화방 검색:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms?q=업무&limit=20"
```

특정 방 최근 메시지:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms/123456789/messages?limit=100"
```

날짜별 메시지:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms/123456789/messages?date=2026-07-26&limit=500"
```

기간별 메시지:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms/123456789/messages?from=2026-07-20&to=2026-07-26&limit=1000"
```

시간 범위:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms/123456789/messages?from=2026-07-26T09:00&to=2026-07-26T18:00"
```

대화방 멤버:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/rooms/123456789/members?limit=1000"
```

유저 검색:

```powershell
Invoke-RestMethod "http://127.0.0.1:8780/api/users?q=홍길동&limit=20"
```

CSV export:

```powershell
Invoke-WebRequest "http://127.0.0.1:8780/api/rooms/123456789/export?format=csv&date=2026-07-26" -OutFile messages.csv
```

PowerShell 환경에서 `Invoke-WebRequest`가 이상하게 동작하면 `curl.exe`를 사용해도 됩니다.

```powershell
curl.exe -L "http://127.0.0.1:8780/api/rooms/123456789/export?format=csv&date=2026-07-26" -o messages.csv
```

### API 목록

| Method | Path | 기능 |
|---|---|---|
| `GET` | `/api/status` | 서버/키/DB/메시지 수 상태 확인 |
| `POST` | `/api/recover` | KakaoTalk 메모리에서 SQLCipher raw key 복구 |
| `POST` | `/api/sync` | 기존 키로 DB 복호화 + 통합 수집 |
| `POST` | `/api/recover-sync` | 키 복구 후 복호화 + 통합 수집 |
| `GET` | `/api/rooms` | 대화방 목록/검색 |
| `GET` | `/api/rooms/{chatId}/messages` | 특정 방 메시지 조회 |
| `GET` | `/api/rooms/{chatId}/members` | 특정 방 멤버 조회 |
| `GET` | `/api/rooms/{chatId}/export` | 특정 방 메시지 JSON/CSV export |
| `GET` | `/api/users` | 유저/연락처 검색 |
| `GET` | `/api/jobs` | 저장된 자동화 작업 조회 |
| `POST` | `/api/jobs` | 자동화 작업 저장 |
| `DELETE` | `/api/jobs?id=...` | 자동화 작업 삭제 |
| `GET` | `/api/style` | 요약 스타일 조회 |
| `POST` | `/api/style` | 요약 스타일 저장 |

### LLM/자동화에서 쓰는 흐름

로컬 LLM, Codex, Python 스크립트, n8n, Dify 같은 도구에서는 다음처럼 쓰면 됩니다.

```text
1. GET /api/status
   ready 여부 확인

2. ready=false이면 POST /api/recover-sync
   사용자가 KakaoTalk PC에서 필요한 방을 열어둔 뒤 실행

3. GET /api/rooms?q=검색어
   사용자가 원하는 대화방을 선택

4. GET /api/rooms/{chatId}/messages?from=...&to=...
   필요한 기간의 메시지만 조회

5. LLM이 messages 배열을 요약/분류/액션아이템 추출
```

Python 예시:

```python
import requests

base = "http://127.0.0.1:8780"

status = requests.get(f"{base}/api/status").json()
if not status["ready"]:
    requests.post(f"{base}/api/recover-sync").raise_for_status()

rooms = requests.get(f"{base}/api/rooms", params={"q": "업무", "limit": 10}).json()["rooms"]
room = rooms[0]

messages = requests.get(
    f"{base}/api/rooms/{room['chatId']}/messages",
    params={"from": "2026-07-20", "to": "2026-07-26", "limit": 1000},
).json()["messages"]

print(room["title"], len(messages))
```

### 프로젝트 구조

```text
kakao-cli-win/
  kwin/                  # CLI, 메모리 키 복구, 복호화, 수집 로직
  backend/server.py      # localhost API 서버 + React 빌드 서빙
  web/                   # React + Vite UI
  data/
    output/              # v2_keys.json, 복호화 DB, messages_v2.sqlite
    config/              # automation_jobs.json, summary_style.json
    backup/              # reset-first-run.ps1 백업 결과
  reset-first-run.ps1
```

### 처음 상태로 테스트하기

현재 복구된 키와 결과물을 백업한 뒤, 처음 설치한 사람처럼 다시 테스트하려면:

```powershell
cd kakao-cli-win
.\reset-first-run.ps1
python backend\server.py --port 8780
```

스크립트는 삭제하지 않고 아래 위치로 이동합니다.

```text
data\backup\first-run-YYYYMMDD-HHMMSS\
```

자동화 설정은 유지하고 DB 키/복호화 결과만 초기화하려면:

```powershell
.\reset-first-run.ps1 -KeepConfig
```

## CLI 직접 실행

```powershell
python -m kwin v2recover
python -m kwin v2decrypt
python -m kwin v2collect
python -m kwin v2sync
python -m kwin v2view
python -m kwin v2serve
```

## 중요한 동작

- SQLCipher raw key는 같은 PC, 같은 계정, 같은 로컬 DB 파일 기준으로 대체로 유지됩니다.
- 로그아웃 후 같은 계정으로 다시 로그인한다고 해서 기존 DB 키가 항상 바뀌는 것은 아닙니다.
- 새 DB 파일이나 아직 메모리에 로드되지 않은 대화방은 `v2recover`를 다시 실행해야 할 수 있습니다.
- KakaoTalk에서 해당 대화방을 열어둔 상태일수록 키 후보를 찾을 가능성이 높습니다.
- API의 날짜/시간 파라미터는 KST 기준입니다.

## 오픈채팅 멤버 이름 관련

64비트 클라이언트는 `talkUser.sqlite`의 `Profiles`에 오픈채팅 프로필(방별 닉네임)을 캐시합니다. 여기에 없는 멤버(나간 사람 등)는
오프라인 DB만으로는 이름을 알 수 없어 ID로 남습니다. 오픈 1:1 방은 상대의 오픈채팅 닉네임으로 이름을 짓고, 어느 오픈프로필로 온 대화인지
`rooms.openLinkName`에 남깁니다.

## GitHub 공유/커밋 전 주의

커밋하면 안 되는 파일:

```text
data/
v2_keys.json
memory_inspection.txt
userid_result.txt
*.edb
*.sqlite
*.sqlite-*
node_modules/
web/dist/
```

공유하거나 커밋할 때는 저장소 폴더에서 개인 데이터와 빌드 산출물을 제거한 clean 상태로 만들어야 합니다.

`.gitignore`에 기본 반영되어 있습니다.

## 이용 안내

이 프로젝트는 Kakao와 관련이 없는 비공식 도구입니다. 본인이 소유하거나
접근 권한이 있는 데이터에만 사용해야 합니다. 사용자는 관련 법률과 서비스
약관을 준수할 책임이 있으며, 프로젝트 작성자는 사용 과정에서 발생하는
데이터 손실, 계정 문제 또는 기타 손해에 책임을 지지 않습니다.

## 라이선스

이 프로젝트는 [MIT License](LICENSE)로 배포됩니다.
