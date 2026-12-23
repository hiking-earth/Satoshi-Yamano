"""进程内滑动窗口限流（ratelimit.py）

职责：为拍照识别（10 次/分钟、100 次/日）与语音转写（10 次/分钟、200 次/日）提供按 owner 的限流。
说明：单进程内存计数足以保护 MVP 配额；多副本部署时需替换为共享存储（代码保持接口不变）。
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict


class SlidingLimiter:
    def __init__(self) -> None:
        self._events: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check(self, key: str, per_minute: int, per_day: int) -> tuple[bool, int]:
        """返回 (是否允许, 建议重试秒数)；超限时记录不写入。"""
        now = time.time()
        with self._lock:
            events = [t for t in self._events[key] if now - t < 86400]
            day_events = events
            minute_events = [t for t in events if now - t < 60]
            if len(day_events) >= per_day:
                self._events[key] = day_events
                retry = max(1, int(86400 - (now - day_events[0])))
                return False, retry
            if len(minute_events) >= per_minute:
                self._events[key] = day_events
                retry = max(1, int(60 - (now - minute_events[0])))
                return False, retry
            day_events.append(now)
            self._events[key] = day_events
        return True, 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


limiter = SlidingLimiter()
