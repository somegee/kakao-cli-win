# 에이전트 추천 프롬프트

Claude Code 같은 코딩 에이전트에게 이 도구로 카카오톡 대화를 다루게 할 때 그대로 붙여 쓰는 프롬프트입니다.
`{ }` 부분만 바꿔 쓰세요. 에이전트는 이 저장소 폴더에서 실행한다고 가정합니다.

## 0. 공통 규칙 (두 프롬프트 앞에 함께 붙이기)

```text
너는 내 PC의 kakao-cli-win 저장소에서 일한다. 규칙:
- 파이썬은 .venv\Scripts\python 으로 실행한다(가상환경을 다른 곳에 만들었으면 그 경로로).
  출력 한글·이모지가 깨지지 않게 명령마다 PYTHONIOENCODING=utf-8 을 붙인다.
- 원본 카카오톡 파일(.edb)과 카카오톡 프로세스는 읽기만 한다. 지우거나 고치지 않는다.
- 대화 원문·열쇠(v2_keys.json)를 외부 서비스·웹·git에 올리지 않는다. 화면에도 내가 요청한 범위만 보여 준다.
- 데이터는 data\output\<user>\messages_v2.sqlite 를 읽기 전용으로 연다(KAKAO_WIN_OUT 이 있으면 그 아래).
  <user>는 사용자 폴더(해시 이름)다. 하나면 그것을 쓰고, 여럿이면 나에게 묻는다.
  표: rooms(chatId, title, type, activeMembersCount, lastUpdatedAt, openLinkName),
      messages(chatId, logId, authorName, type, message, sentAt, sentAtIso)
  type: MultiChat=단톡, DirectChat=1:1, OM=오픈채팅, OD=오픈 1:1, PlusChat=기업 채널, MemoChat=나와의 채팅
  시각(lastUpdatedAt, sentAt)은 유닉스 초. 날짜는 한국 시간(KST)으로 바꿔 보여 준다.
  activeMembersCount(인원)는 나를 포함한 수다(1:1이면 2).
- 기간 말: "최근 N일" = 오늘을 포함한 달력 N일(KST 00:00 기준). 날짜 범위는 시작일 00:00 ~ 종료일 24:00(KST). "전체" = 기간 제한 없음.
- 방 지정: 번호(직전 목록 기준) 또는 정확한 방 이름. 같은 이름의 방이 여럿이면 chatId·인원을 보여 주고 나에게 고르게 한다.
  목록을 보여 줄 때는 방마다 chatId를 기억해 둔다(표에는 안 보여도 됨).
- 기간으로 거르는 kwin 명령은 없다. messages_v2.sqlite 를 직접 조회하는 짧은 파이썬 스크립트를 쓴다.
- 메시지가 0개인 방은 아직 열쇠가 없는 방이다. 그 방은 지어내지 말고 "수집 필요"로 표시한다.
```

## 1. 채팅방 리스트업

```text
카카오톡 채팅방 목록을 뽑아 줘.

조건
- 기간: 최근 {7}일 안에 대화가 있었던 방 (rooms.lastUpdatedAt 기준)
- 종류: {단톡, 1:1, 오픈채팅}  (기업 채널 PlusChat 은 빼기)
- 이름에 {키워드}가 들어간 방만  (없으면 이 줄 지우기)

순서
1. 먼저 .venv\Scripts\python -m kwin v2sync 로 최신화한다. 실패하면 멈추고 오류를 보여 준다.
2. messages_v2.sqlite 에서 위 조건으로 방을 고른다.
3. 아래 표로 보여 준다. 마지막 대화가 최근인 순서.
   | 번호 | 마지막 대화(KST) | 종류 | 방 이름 | 인원 | 가져온 메시지 수 |
   - 오픈 1:1(OD)은 방 이름 옆에 "(오픈프로필 {openLinkName})"를 붙인다.
   - 가져온 메시지가 0이면 "수집 필요"로 적는다.
4. 표 아래에 "수집 필요" 방 개수와, 그 방들을 가져오려면 카카오톡에서 방 창을 열어야 한다는 안내를 한 줄 붙인다.
5. 내가 번호로 방을 고를 수 있게 기다린다. 대화 내용은 아직 보여 주지 않는다.
```

## 2. 고른 방의 기간별 대화 수집

```text
아래 방들의 대화를 수집해 줘.

방과 기간
- {번호 또는 방 이름 1}: {2026-12-01} ~ {2026-12-07}
- {번호 또는 방 이름 2}: 최근 {3}일
- {번호 또는 방 이름 3}: 전체

순서
1. 방마다 messages_v2.sqlite 의 메시지 수를 확인한다.
2. 메시지가 0개인 방(열쇠 없음)은 그 방만 보류하고, 나머지 방은 3~5단계를 끝까지 진행한다. 보류한 방은:
   - 나에게 "카카오톡에서 {방 이름} 창을 열어 주세요"라고 요청한다.
     오픈 1:1(OD)이면 "오픈프로필 {openLinkName} 창에서 {방 이름} 대화를 눌러 1:1 창을 열어 주세요"라고 한다.
   - 내가 열었다고 하면 .venv\Scripts\python -m kwin v2recover 다음 v2sync 를 실행한다.
   - 그래도 0개면 v2recover 출력의 "codec contexts: N, candidate keys: M"을 보여 주고,
     M이 N보다 훨씬 작으면 --max-region-mb 4096 으로 한 번 더 시도한다. 그래도 안 되면 멈추고 알린다.
3. 메시지가 있는 방은 v2sync 로 최신화한 뒤, 지정한 기간(KST, 시작일 00:00 ~ 종료일 24:00)의 메시지만 뽑는다.
4. 결과를 data\output\<user>\exports\kakao-{오늘날짜}.json 으로 저장한다. 형식:
   {"rooms": [{"chatId", "title", "type", "range": {"from", "to"}, "status": "ok|needs_recover",
               "messageCount", "messages": [{"sentAtIso", "author", "text"}]}]}
   range 의 from/to 는 KST ISO 문자열, "전체"는 둘 다 null.
5. 화면에는 방마다 "방 이름 · 기간 · 메시지 수"만 보여 주고, 저장한 파일 경로를 알려 준다.
   대화 원문은 내가 요청할 때만 보여 준다.
```

## (선택) 3. 수집한 대화로 후속 작업

```text
방금 저장한 {파일 경로}를 읽고, 방마다 {3줄 요약 / 할 일 목록 / 일정만 뽑기} 해 줘.
사람 이름은 그대로 두되, 원문 인용은 한 방에 2문장까지만.
```
