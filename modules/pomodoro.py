import time
import threading
from typing import Callable, Optional


class PomodoroTimer:
    def __init__(self, work_min: int = 25, break_min: int = 5):
        self.work_min = work_min
        self.break_min = break_min
        self.work_sec = work_min * 60
        self.break_sec = break_min * 60

        self._remaining: int = 0
        self._phase: str = 'idle'      # idle | work | break
        self._session_count: int = 0
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._on_complete: Optional[Callable] = None

    def start_work(self, on_complete: Optional[Callable] = None):
        self._start('work', self.work_sec, on_complete)

    def start_break(self, on_complete: Optional[Callable] = None):
        self._start('break', self.break_sec, on_complete)

    def _start(self, phase: str, duration: int, on_complete: Optional[Callable]):
        self.stop()  # cancel any existing run
        self._phase = phase
        self._remaining = duration
        self._running = True
        self._on_complete = on_complete
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        self._phase = 'idle'
        self._remaining = 0

    def _run(self):
        while self._running and self._remaining > 0:
            time.sleep(1)
            if self._running:
                self._remaining -= 1

        if self._remaining == 0 and self._running:
            self._running = False
            if self._phase == 'work':
                self._session_count += 1
            self._phase = 'idle'
            if self._on_complete:
                try:
                    self._on_complete()
                except Exception:
                    pass

    # ── read-only properties

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def phase(self) -> str:
        return self._phase

    @property
    def remaining(self) -> int:
        return self._remaining

    @property
    def session_count(self) -> int:
        return self._session_count

    def get_display(self) -> str:
        """MM:SS format."""
        m, s = divmod(self._remaining, 60)
        return f"{m:02d}:{s:02d}"

    def get_percent_done(self) -> float:
        """How much of the current phase is complete (0–100)."""
        total = self.work_sec if self._phase == 'work' else self.break_sec
        if total == 0:
            return 0.0
        elapsed = total - self._remaining
        return min(100.0, (elapsed / total) * 100)
