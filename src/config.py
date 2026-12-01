"""Central configuration. Everything that can change an output is versioned here."""
from __future__ import annotations

import hashlib
import os
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_WORKSPACE = PROJECT_ROOT / "runtime"

# Fixed "as of" date so demo runs are reproducible; override with --as-of.
DEFAULT_AS_OF = date(2026, 11, 30)

# Version stamps recorded in every run manifest, feature row and plan.
RULES_VERSION = "gates-1.0"
FEATURE_SET_VERSION = "fs-1.0"
PLANNER_VERSION = "planner-1.0"

MAX_RECORD_AGE_DAYS = 90
DEFAULT_BANDWIDTH_HOURS = 4.0       # fallback when the schedule feed is missing
EVAL_LAG_DAYS = 5                   # evaluation checkpoint = module end (Friday) + 5 days
MAX_SCHEDULE_WEEKS = 104            # guard against plans that can never finish
INGEST_RETRY_ATTEMPTS = 3
INGEST_RETRY_DELAY_S = 0.2

# Outcome fields that must never reach features (data-leakage guard).
LEAKAGE_FIELDS = (
    "postTrainingScore",
    "postTrainingEvaluation",
    "promotionOutcome",
    "pocOutcome",
    "probationResult",
)

_SALT = os.environ.get("AAS_PSEUDONYM_SALT", "aas-demo-salt-change-me")


def pseudonymise(employee_id: str) -> str:
    """Stable salted pseudonym used in analytical (OLAP) tables instead of the raw id."""
    return hashlib.sha256(f"{_SALT}:{employee_id}".encode()).hexdigest()[:12]
