"""Progress of the running analysis. Time left is an estimate, because model speed varies."""

import math
import threading
import time

# Rough times measured with deepseek-v4.1-flash on 3 short files and a 198-page report
PART_SECONDS = 20
REPAIR_SECONDS = 10
ASSESS_SECONDS = 30  # plus the next line for every part that was read
ASSESS_PART_SECONDS = 3
REVIEW_SECONDS = 25
LATE_SECONDS = 10  # shown as time left once a stage overruns, so the bar does not sit at 99%


class Progress:
    def __init__(self, workers: int, clock=time.monotonic):
        self.workers = workers
        self.clock = clock
        self.lock = threading.Lock()
        self.running = False
        self.error: dict | None = None
        self.result: dict | None = None
        self.start()
        self.running = False

    def start(self) -> None:
        with self.lock:
            self.running, self.error, self.result = True, None, None
            self.stage, self.done, self.total, self.percent = "reading", 0, 0, 0
            self.parts = 0
            self.started = self.stage_started = self.clock()

    def finish(self, error: dict | None = None, result: dict | None = None) -> None:
        with self.lock:
            self.running, self.error, self.result = False, error, result

    def enter(self, stage: str, total: int = 1) -> None:
        with self.lock:
            self.stage, self.done, self.total = stage, 0, total
            self.stage_started = self.clock()
            if stage == "reading":
                self.parts = total

    def step(self) -> None:
        with self.lock:
            self.done += 1

    def _remaining(self) -> float:
        spent = self.clock() - self.stage_started
        assessing = ASSESS_SECONDS + ASSESS_PART_SECONDS * self.parts
        if self.stage == "assessing":
            return max(assessing + REVIEW_SECONDS - spent, LATE_SECONDS)
        if self.stage == "reviewing":
            return max(REVIEW_SECONDS - spent, LATE_SECONDS)
        if self.stage == "repairing":
            return max(REPAIR_SECONDS - spent, 0) + assessing + REVIEW_SECONDS
        left = self.total - self.done
        if self.done >= self.workers:  # enough parts are finished to use the real speed
            reading = spent / self.done * left
        else:
            reading = max(math.ceil(self.total / self.workers) * PART_SECONDS - spent, 0)
        return reading + REPAIR_SECONDS + assessing + REVIEW_SECONDS

    def snapshot(self) -> dict:
        with self.lock:
            if not self.running:
                return {"running": False, "error": self.error, "result": self.result}
            elapsed, remaining = self.clock() - self.started, self._remaining()
            percent = int(100 * elapsed / max(elapsed + remaining, 1))
            self.percent = min(max(self.percent, percent), 99)  # never moves backwards
            return {
                "running": True,
                "stage": self.stage,
                "done": self.done,
                "total": self.total,
                "percent": self.percent,
                "elapsed": round(elapsed),
                "remaining": round(remaining),
                "late": remaining <= LATE_SECONDS,
            }
