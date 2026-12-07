# 예시 템플릿: 카카오톡 방 고르기 → 수집 → 기간 → 결과

PC 카카오톡 대화를 "사람이 고르고, 확인하고, 결과를 넘겨받는" 흐름의 예시입니다.
`demo.html`은 **가짜 데이터**로 만든 화면이라 카카오톡 없이 바로 열어 볼 수 있습니다.

```
python examples/room-picker/build_demo.py   # demo.html 다시 만들기
```

## 흐름

| 단계 | 화면 | 하는 일 |
|---|---|---|
| 1. 방 고르기 | 방 목록 + 체크박스 | 검색, 목록 기간(마지막 대화 기준), 종류(단톡·1:1·오픈채팅·오픈 1:1), 기업 채널 숨기기. **가져올 대화 기간**을 선택한 방 전체 기본값으로 정함 |
| 2. 수집 (v2serve만) | 방별 상태 | 카카오톡에서 방 창을 열면 실시간으로 "창 열림"으로 바뀌고 자동 수집. 열린 방은 한 번에 묶어 수집, 수집 중 누른 재시도는 대기열 |
| 3. 기간·대화 확인 | 방 목록 + 대화 | 방마다 대화 기간(전체·7일·30일·직접 지정)을 바꾸고 대화를 확인 |
| 4. 결과 | 결과 JSON + 내보내기 | JSON·CSV·텍스트로 내려받기/복사, v2serve에서는 PC에 저장 |

`demo.html`은 파일 모드라 2단계가 없습니다. 실제 데이터로는 아래 두 방식 중 하나로 엽니다.

- `python -m kwin v2view` → `data/<user>/viewer.html` (파일 모드, 수집은 CLI로)
- `python -m kwin v2serve` → `http://127.0.0.1:<port>/?t=<비밀값>` (수집 단계 포함)

## 결과 형식

`window.kakaoPicker.getResult()`, `kakao-picker:result` 이벤트, 내보낸 JSON이 모두 같은 형식입니다.

```json
{
  "generatedAt": "2026-12-07T13:00:00.000Z",
  "summary": {"rooms": 2, "ok": 1, "needsRecover": ["하린"], "messages": 120},
  "rooms": [
    {
      "chatId": "9000000000000001", "title": "주말 등산 모임", "kind": "단톡", "members": 6,
      "status": "ok",
      "range": {"preset": "7", "label": "최근 7일", "fromIso": "...", "toIso": "..."},
      "recoveredTotal": 310, "messageCount": 120,
      "messages": [{"logId": "1", "author": "도윤", "isMe": false, "type": 1,
                    "display": "오늘 몇 시에 만나요?", "text": "오늘 몇 시에 만나요?", "sentAtIso": "..."}]
    },
    {
      "chatId": "9000000000000005", "title": "하린", "status": "needs_recover", "messages": [],
      "recover": {"reason": "...", "needsUser": "카카오톡 로그인·잠금 해제 + 이 방 창 열기",
                  "openRoom": {"title": "하린", "chatId": "9000000000000005"}, "commands": ["..."]}
    }
  ]
}
```

- `status: "needs_recover"`인 방은 에이전트가 `recover` 안내를 보고 사람에게 방 열기를 요청하면 됩니다.
- `display`는 화면에 보인 문구(사진·이모티콘·보이스톡은 `[사진]` 같은 표시), `text`는 원문입니다.

## v2serve API (같은 PC에서만)

모든 요청에 `X-Kakao-Token` 헤더(페이지는 `?t=`)가 필요하고, Host·Origin이 서버 자신이 아니면 403입니다.

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/windows?chatIds=a,b` | 지금 열린 카카오톡 방 창 제목과 방별 열림 여부 |
| POST | `/api/recover` | `{"rooms":[{"chatId":"...","force":false}]}` 열린 방을 묶어 `v2recover` → `v2sync` 실행. 하나도 안 열렸으면 412 |
| GET | `/api/job` | 진행 상황(단계, 경과 초, 로그 끝부분, 방별 결과) |
| GET | `/api/room?chatId=...` | 방 하나의 정보와 메시지 |
| POST | `/api/export` | `{"format":"json|csv|txt","content":"..."}`를 `data/<user>/exports/`에 저장 |

## 고쳐 쓰기

- 화면은 `kwin/viewer_template.html` 하나입니다. `/*__KAKAO_DATA__*/null`(방·메시지)과 `/*__KAKAO_SERVER__*/null`(`{token}` 또는 null) 자리에 값이 들어갑니다.
- 데이터 형식은 `kwin/viewer.py`의 `build_payload()`를 보면 됩니다. 메시지는 방마다 `{"authors": {...}, "rows": [[logId, authorId, type, text, sentAt], ...]}`로 줄여 담습니다.
- 실제 대화가 들어간 `viewer.html`이나 v2serve 주소는 외부에 올리지 마세요.
