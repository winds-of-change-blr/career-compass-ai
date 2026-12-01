import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.catalogue import Catalogue          # noqa: E402
from src.orchestrator import Pipeline        # noqa: E402

DATA = ROOT / "data"
AS_OF = date(2026, 11, 30)


@pytest.fixture
def catalogue():
    return Catalogue.load(DATA / "catalogue.json")


@pytest.fixture
def registry():
    return json.loads((DATA / "jd_registry.json").read_text())


@pytest.fixture
def load():
    return lambda name: json.loads((DATA / name).read_text())


@pytest.fixture
def run_pipeline(tmp_path):
    def _run(name="ws", data_dir=DATA, **kw):
        p = Pipeline(data_dir, tmp_path / name, AS_OF, retry_delay=0, **kw)
        return p, p.run()
    return _run
