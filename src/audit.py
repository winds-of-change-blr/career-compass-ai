"""Structured (JSON-lines) audit log. Never put raw PII in `details`."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

_console = logging.getLogger("audit")


class AuditLog:
    def __init__(self, path: Path, run_id: str):
        self.path = Path(path)
        self.run_id = run_id
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, stage: str, event: str, record_id: Optional[str] = None,
            level: str = "INFO", **details) -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "run_id": self.run_id,
            "stage": stage,
            "event": event,
            "record_id": record_id,
            "level": level,
            "details": details,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")
        _console.log(getattr(logging, level, logging.INFO), "[%s] %s %s %s",
                     stage, event, record_id or "-", details or "")

    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line]
