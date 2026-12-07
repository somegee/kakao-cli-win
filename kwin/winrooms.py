"""Which KakaoTalk chat-room windows are open right now (Windows only).

The 64-bit client (Qt6) opens each chat room as its own top-level window whose
title is the room name, so a visible window list tells us which rooms are open.
"""
from __future__ import annotations

import csv
import io
import re
import subprocess
import sys
from typing import List, Optional, Set

PROCESS_NAMES = ("KakaoTalkUI.exe", "KakaoTalk.exe")
MIN_CONTAIN_RATIO = 0.8
NON_ROOM_TITLES = {"KakaoTalkUI", "카카오톡", "KakaoTalk", "날짜 표시"}


def _kakao_pids() -> Set[int]:
    pids: Set[int] = set()
    for name in PROCESS_NAMES:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {name}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, errors="replace",
        ).stdout
        for row in csv.reader(io.StringIO(out)):
            if len(row) > 1 and row[1].isdigit():
                pids.add(int(row[1]))
    return pids


def open_room_titles() -> Optional[List[str]]:
    """Titles of visible KakaoTalk room windows; None when not on Windows."""
    if sys.platform != "win32":
        return None
    import ctypes
    import ctypes.wintypes as wt

    user32 = ctypes.windll.user32
    pids = _kakao_pids()
    titles: List[str] = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def on_window(hwnd, _lparam):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in pids or not user32.IsWindowVisible(hwnd):
            return True
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        if "QWindowIcon" not in cls.value:
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value.strip()
        if title and title not in NON_ROOM_TITLES:
            titles.append(title)
        return True

    user32.EnumWindows(on_window, 0)
    return titles


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def is_room_open(room_title: str, titles: List[str]) -> bool:
    """Exact match after whitespace cleanup, or one title containing the other."""
    want = _norm(room_title)
    for title in titles:
        got = _norm(title)
        if got == want:
            return True
        short, long_ = sorted((got, want), key=len)
        # Containment only when the titles are nearly the same length, so
        # "Book club" does not count as "Book club 2024".
        if len(short) >= 2 and short in long_ and len(short) / len(long_) >= MIN_CONTAIN_RATIO:
            return True
    return False
