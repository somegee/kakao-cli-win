"""Build examples/room-picker/demo.html from kwin/viewer_template.html with
made-up rooms and messages, so the flow can be tried without KakaoTalk data.

    python examples/room-picker/build_demo.py
"""
from __future__ import annotations

import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

from kwin import viewer  # noqa: E402

ME = "1000"
PEOPLE = {"1001": "도윤", "1002": "하린", "1003": "서준", "1004": "지아", "1005": "민재", "1006": "유나"}
LINES = [
    "오늘 몇 시에 만나요?", "저 10분 늦을 것 같아요", "자료 올렸어요, 확인 부탁드려요", "좋아요!",
    "점심 뭐 먹을까요", "회의록 정리해서 공유할게요", "주말에 비 온대요", "사진 잘 나왔네요",
    "다음 주 일정 다시 맞춰 봐요", "고생하셨습니다", "링크 열리나요?", "넵 알겠습니다",
]
# (chatId, title, type, members, member ids, recovered?)
ROOMS = [
    ("9000000000000001", "주말 등산 모임", "MultiChat", 6, ["1001", "1002", "1003", "1004", "1005"], True),
    ("9000000000000002", "프로젝트 A팀", "MultiChat", 4, ["1002", "1003", "1006"], True),
    ("9000000000000003", "도윤", "DirectChat", 2, ["1001"], True),
    ("9000000000000004", "동네 러닝 크루", "OM", 23, ["1004", "1005", "1006"], False),
    ("9000000000000005", "하린", "DirectChat", 2, ["1002"], False),
    ("9000000000000006", "나와의 채팅", "MemoChat", 1, [], True),
    ("9000000000000007", "예시 쇼핑몰", "PlusChat", 2, [], False),
    ("9000000000000008", "유나", "OD", 2, ["1006"], True),
]


def _messages(member_ids, days, per_day, rng, now):
    authors = {ME: "나", **{m: PEOPLE[m] for m in member_ids}}
    rows = []
    log_id = 1
    for d in range(days, -1, -1):
        for _ in range(rng.randint(0, per_day)):
            sent = int(now - d * 86400 - rng.randint(0, 80000))
            who = ME if not member_ids or rng.random() < 0.35 else rng.choice(member_ids)
            rows.append([str(log_id), who, 1, rng.choice(LINES), sent])
            log_id += 1
    rows.sort(key=lambda r: r[4])
    return {"authors": authors, "rows": rows}


def build(path: str) -> None:
    rng = random.Random(7)
    now = time.time()
    rooms, messages = [], {}
    for i, (cid, title, rtype, members, ids, recovered) in enumerate(ROOMS):
        msgs = _messages(ids, 45, 12, rng, now) if recovered else None
        last = msgs["rows"][-1][4] if msgs and msgs["rows"] else int(now - (i + 1) * 5400)
        rooms.append({"chatId": cid, "title": title, "type": rtype, "members": members,
                      "lastAt": last, "recovered": len(msgs["rows"]) if msgs else 0})
        if msgs:
            messages[cid] = msgs
    rooms.sort(key=lambda r: r["lastAt"], reverse=True)
    payload = {"me": ME, "rooms": rooms, "messages": messages}
    with open(path, "w", encoding="utf-8") as f:
        f.write(viewer.render_html(payload))


if __name__ == "__main__":
    out = os.path.join(HERE, "demo.html")
    build(out)
    print("wrote", out)
