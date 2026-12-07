"""Build a local HTML picker: room list -> select -> read -> return JSON.

The page embeds real chat data, so it is written under data/ (git-ignored)
and is meant to be opened locally, never published.
"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Any, Dict, List, Optional

MESSAGES_PER_ROOM: Optional[int] = None  # None = every recovered message
TEMPLATE = os.path.join(os.path.dirname(__file__), "viewer_template.html")
ME_TALKUSER_TYPE = -10  # TalkUser.type of the logged-in account (64-bit client)


def _find_me(dec_dir: str) -> Optional[int]:
    path = os.path.join(dec_dir, "talkUser.sqlite")
    if not os.path.exists(path):
        return None
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        row = con.execute(
            "SELECT userId FROM TalkUser WHERE type = ? LIMIT 1", (ME_TALKUSER_TYPE,)
        ).fetchone()
        return int(row[0]) if row else None
    except sqlite3.Error:
        return None
    finally:
        con.close()


def _rooms(con: sqlite3.Connection) -> List[Dict[str, Any]]:
    cols = {r[1] for r in con.execute("PRAGMA table_info(rooms)")}
    via = "r.openLinkName" if "openLinkName" in cols else "NULL"  # older outputs
    rows = con.execute(
        f"SELECT r.chatId, r.title, r.type, r.activeMembersCount, r.lastUpdatedAt, "
        f"(SELECT count(*) FROM messages m WHERE m.chatId = r.chatId), {via} "
        "FROM rooms r ORDER BY r.lastUpdatedAt DESC"
    )
    return [
        {"chatId": str(c), "title": t or f"chatId:{c}", "type": ty or "",
         "members": n or 0, "lastAt": lu or 0, "recovered": cnt, "via": v}
        for c, t, ty, n, lu, cnt, v in rows
    ]


def _messages(con: sqlite3.Connection, chat_id: str) -> Dict[str, Any]:
    """Compact form: authors once, rows as [logId, authorId, type, text, sentAt]."""
    limit = MESSAGES_PER_ROOM if MESSAGES_PER_ROOM else -1
    rows = con.execute(
        "SELECT logId, authorId, authorName, type, message, sentAt FROM messages "
        "WHERE chatId = ? ORDER BY sentAt DESC, logId DESC LIMIT ?",
        (int(chat_id), limit),
    ).fetchall()
    authors: Dict[str, str] = {}
    out: List[List[Any]] = []
    for log_id, author_id, name, mtype, text, sent_at in reversed(rows):
        aid = str(author_id)
        authors.setdefault(aid, name or aid)
        out.append([str(log_id), aid, mtype, text or "", sent_at or 0])
    return {"authors": authors, "rows": out}


def _open_db(out_dir: str) -> sqlite3.Connection:
    db = os.path.join(out_dir, "messages_v2.sqlite")
    if not os.path.exists(db):
        raise FileNotFoundError(f"{db} not found. Run v2sync first.")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True)


def build_payload(out_dir: str) -> Dict[str, Any]:
    """Every room plus every recovered message, ready to embed."""
    con = _open_db(out_dir)
    try:
        rooms = _rooms(con)
        messages = {r["chatId"]: _messages(con, r["chatId"]) for r in rooms if r["recovered"]}
    finally:
        con.close()
    me = _find_me(os.path.join(out_dir, "v2_decrypted"))
    return {"me": str(me) if me else None, "rooms": rooms, "messages": messages}


def room_payload(out_dir: str, chat_id: str) -> Dict[str, Any]:
    """One room's metadata and messages (for the live server)."""
    con = _open_db(out_dir)
    try:
        room = next((r for r in _rooms(con) if r["chatId"] == chat_id), None)
        messages = _messages(con, chat_id) if room and room["recovered"] else None
    finally:
        con.close()
    return {"room": room, "messages": messages}


def room_titles(out_dir: str, chat_ids: List[str]) -> Dict[str, str]:
    if not chat_ids:
        return {}
    con = _open_db(out_dir)
    try:
        marks = ",".join("?" * len(chat_ids))
        return {str(c): t or "" for c, t in con.execute(
            f"SELECT chatId, title FROM rooms WHERE chatId IN ({marks})",
            [int(c) for c in chat_ids])}
    finally:
        con.close()


def recovered_counts(out_dir: str) -> Dict[str, int]:
    con = _open_db(out_dir)
    try:
        return {str(c): n for c, n in con.execute(
            "SELECT chatId, count(*) FROM messages GROUP BY chatId")}
    finally:
        con.close()


def _embed(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def render_html(payload: Dict[str, Any], server: Optional[Dict[str, Any]] = None) -> str:
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    return (html.replace("/*__KAKAO_DATA__*/null", _embed(payload))
                .replace("/*__KAKAO_SERVER__*/null", _embed(server)))


def build_viewer(out_dir: str, html_path: str) -> int:
    """Write the picker HTML (file mode). Returns the number of rooms embedded."""
    payload = build_payload(out_dir)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(payload))
    return len(payload["rooms"])
