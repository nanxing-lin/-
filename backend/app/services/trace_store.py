from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from app.config import settings


class TraceStore:
    def write(self, event: dict[str, Any]) -> None:
        timestamp = datetime.now(timezone.utc)
        payload = {
            "timestamp": timestamp.isoformat(),
            **event,
        }
        path = settings.data_dir / "traces" / f"{timestamp.date().isoformat()}.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
