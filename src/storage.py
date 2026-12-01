"""Multi-layer storage (file / SQLite based so the prototype stays stdlib-only).

  Bronze      raw payloads as received (government IDs redacted at write time)
  Silver      validated, privacy-scrubbed employee records
  Quarantine  rejected records: redacted payload + every failure reason
  OLTP        low-latency operational store (SQLite): active plans, versions, diffs, online features
  OLAP        append-only analytical tables (JSONL), keyed by pseudonym, never by name
  Vector      small hashed bag-of-words index over catalogue/rubric documents
"""
from __future__ import annotations

import json
import math
import re
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any, Optional

from . import rbac
from .models import EmployeeRecord, FeatureRow, Plan
from .utils import redact_payload, safe_name, stable_hash

MARKER = ".aas_workspace"
SUBDIRS = ("bronze", "silver", "quarantine", "warehouse", "audit", "runs", "outputs", "vector")


class Workspace:
    def __init__(self, root: Path, fresh: bool = False):
        self.root = Path(root)
        if fresh and self.root.exists():
            if (self.root / MARKER).exists():
                shutil.rmtree(self.root)
            elif any(self.root.iterdir()):
                raise ValueError(f"Refusing to wipe {self.root}: not a pipeline workspace")
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / MARKER).write_text("pipeline workspace\n")
        for sub in SUBDIRS:
            (self.root / sub).mkdir(exist_ok=True)

    def path(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)


def _write_json(path: Path, obj: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return path


class BronzeStore:
    def __init__(self, ws: Workspace):
        self.ws = ws

    def write(self, source: Any, record_id: str, raw: Any) -> Path:
        clean = redact_payload(raw, kinds=("GOV_ID",))      # government IDs are never persisted
        name = f"{safe_name(record_id)}__{stable_hash(clean, 10)}.json"
        return _write_json(self.ws.path("bronze", safe_name(source), name), clean)


class SilverStore:
    def __init__(self, ws: Workspace):
        self.ws = ws

    def write(self, record: EmployeeRecord) -> Path:
        return _write_json(self.ws.path("silver", f"{safe_name(record.employee_id)}.json"), record.to_dict())

    def read(self, employee_id: str, role: str = "HR_ADMIN") -> dict:
        data = json.loads(self.ws.path("silver", f"{safe_name(employee_id)}.json").read_text(encoding="utf-8"))
        return rbac.view_record(data, role)

    def read_record(self, employee_id: str) -> EmployeeRecord:
        return EmployeeRecord.from_dict(self.read(employee_id, "HR_ADMIN"))


class QuarantineStore:
    def __init__(self, ws: Workspace):
        self.ws = ws

    def write(self, record_id: str, raw: Any, reasons: list[str], stage: str, run_id: str) -> Path:
        redacted = redact_payload(raw)
        if isinstance(redacted, dict) and isinstance(redacted.get("name"), str):
            redacted["name"] = " ".join(w[:1] + "." for w in redacted["name"].split())   # initials only
        payload = {"record_id": record_id, "stage": stage, "run_id": run_id,
                   "reasons": list(reasons), "payload_redacted": redacted}
        return _write_json(self.ws.path("quarantine", f"{safe_name(record_id)}.json"), payload)

    def list(self) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8"))
                for p in sorted(self.ws.path("quarantine").glob("*.json"))]


class WarehouseStore:
    """OLAP: append-only fact tables."""
    def __init__(self, ws: Workspace):
        self.ws = ws

    def append(self, table: str, row: dict) -> None:
        with self.ws.path("warehouse", f"{table}.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")

    def read(self, table: str) -> list[dict]:
        p = self.ws.path("warehouse", f"{table}.jsonl")
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l] if p.exists() else []


class OLTPStore:
    """Operational store: every plan version is kept (rollback + audit), plus diffs and online features."""
    def __init__(self, ws: Workspace):
        self.db = str(ws.path("oltp.db"))
        with closing(sqlite3.connect(self.db)) as con, con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS plan_versions(
                    employee_id TEXT, version INTEGER, status TEXT, created_at TEXT, payload TEXT,
                    PRIMARY KEY(employee_id, version));
                CREATE TABLE IF NOT EXISTS timeline_diffs(
                    employee_id TEXT, from_version INTEGER, to_version INTEGER, event_id TEXT, payload TEXT,
                    PRIMARY KEY(employee_id, to_version));
                CREATE TABLE IF NOT EXISTS online_features(
                    employee_id TEXT PRIMARY KEY, as_of TEXT, payload TEXT);
            """)

    def _q(self, sql: str, args: tuple = ()) -> list[tuple]:
        with closing(sqlite3.connect(self.db)) as con:
            return con.execute(sql, args).fetchall()

    def _x(self, sql: str, args: tuple = ()) -> None:
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute(sql, args)

    # plans
    def save_plan(self, plan: Plan) -> None:
        self._x("INSERT OR REPLACE INTO plan_versions VALUES (?,?,?,?,?)",
                (plan.employee_id, plan.version, plan.status, str(plan.created_as_of),
                 json.dumps(plan.to_dict(), sort_keys=True)))

    def get_plan(self, employee_id: str, version: Optional[int] = None) -> Optional[Plan]:
        if version is None:
            rows = self._q("SELECT payload FROM plan_versions WHERE employee_id=? ORDER BY version DESC LIMIT 1",
                           (employee_id,))
        else:
            rows = self._q("SELECT payload FROM plan_versions WHERE employee_id=? AND version=?",
                           (employee_id, version))
        return Plan.from_dict(json.loads(rows[0][0])) if rows else None

    def list_versions(self, employee_id: str) -> list[int]:
        return [r[0] for r in self._q("SELECT version FROM plan_versions WHERE employee_id=? ORDER BY version",
                                      (employee_id,))]

    def employees_with_plans(self) -> list[str]:
        return [r[0] for r in self._q("SELECT DISTINCT employee_id FROM plan_versions ORDER BY employee_id")]

    # diffs
    def save_diff(self, diff: dict) -> None:
        self._x("INSERT OR REPLACE INTO timeline_diffs VALUES (?,?,?,?,?)",
                (diff["employee_id"], diff["from_version"], diff["to_version"],
                 diff["event"]["event_id"], json.dumps(diff, sort_keys=True)))

    def get_diffs(self, employee_id: Optional[str] = None) -> list[dict]:
        if employee_id:
            rows = self._q("SELECT payload FROM timeline_diffs WHERE employee_id=? ORDER BY to_version", (employee_id,))
        else:
            rows = self._q("SELECT payload FROM timeline_diffs ORDER BY employee_id, to_version")
        return [json.loads(r[0]) for r in rows]

    # online features
    def put_online_feature(self, row: FeatureRow) -> None:
        self._x("INSERT OR REPLACE INTO online_features VALUES (?,?,?)",
                (row.employee_id, str(row.as_of), json.dumps(row.to_dict(), sort_keys=True)))

    def get_online_feature(self, employee_id: str) -> Optional[FeatureRow]:
        rows = self._q("SELECT payload FROM online_features WHERE employee_id=?", (employee_id,))
        return FeatureRow.from_dict(json.loads(rows[0][0])) if rows else None


class VectorStore:
    """Tiny deterministic embedding index (hashed bag-of-words, cosine similarity)."""
    def __init__(self, dim: int = 256):
        self.dim = dim
        self.docs: dict[str, list[float]] = {}

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for tok in re.findall(r"[a-z0-9+#.]+", text.lower()):
            vec[int(stable_hash(tok, 8), 16) % self.dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def add(self, doc_id: str, text: str) -> None:
        self.docs[doc_id] = self._embed(text)

    def query(self, text: str, k: int = 1) -> list[tuple[float, str]]:
        q = self._embed(text)
        scored = [(sum(a * b for a, b in zip(q, v)), d) for d, v in self.docs.items()]
        return sorted(scored, key=lambda t: (-t[0], t[1]))[:k]

    def save(self, path: Path) -> None:
        _write_json(path, {"dim": self.dim, "docs": self.docs})
