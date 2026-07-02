from __future__ import annotations

from collections import deque
from pathlib import Path


def tail_text(path: Path, max_lines: int = 350) -> str:
    if not path.exists():
        return f"日志文件不存在：\n{path}"

    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            lines = deque(handle, maxlen=max_lines)
    except OSError as exc:
        return f"读取日志失败：{exc}"

    return "".join(lines)


def find_recent_errors(path: Path, max_lines: int = 1000) -> list[str]:
    text = tail_text(path, max_lines=max_lines)
    keywords = (
        "LUA ERROR",
        "MOD ERROR",
        "stack traceback",
        "out of memory",
        "fatal",
        "crash",
        "failed",
        "timed out",
    )
    errors: list[str] = []

    for line in text.splitlines():
        lowered = line.lower()
        if any(keyword.lower() in lowered for keyword in keywords):
            errors.append(line)

    return errors[-100:]
