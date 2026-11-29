# Career Compass AI: L&D Competency & Career-Progression Pipeline

**AI-driven Learning & Development prototype for automated (yet human-verified) employee growth plans.**

Career Compass AI is a production-grade prototype designed to manage employee onboarding, internal promotions, and role shifts through a robust, quality-gated data pipeline. It generates draft learning plans that account for prerequisites, bandwidth, and real-world disruptions.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- `uv` (recommended) or `pip`

### Installation
```bash
# Using uv (fastest)
uv sync

# Using pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Running the Pipeline
```bash
# Default run (simulates as-of 2026-11-30)
python -m src.main

# Custom run with specific date and verbose logging
python -m src.main --as-of 2026-12-07 --workspace ./my-run -v
```

### Running Tests
```bash
python -m pytest
```

---

## 🏗️ Technical Architecture

The system is built as a series of modular stages with strict failure isolation:

| Module | Responsibility |
|---|---|
| **`quality.py`** | **Quality Gates**: 7 gate families including schema validation, JD versioning, contradiction detection, and PII masking/quarantine. |
| **`storage.py`** | **Data Tiering**: Implements Bronze (raw), Silver (cleaned), and Quarantine zones. Uses SQLite for OLTP and JSONL for OLAP/Audit. |
| **`features.py`** | **Feature Store**: Unified code path for online/offline features, skew detection, and point-in-time reads to prevent leakage. |
| **`planner.py`** | **Draft Generation**: Prerequisite-aware topological planning, track-specific policies, and vector-based fallback for module selection. |
| **`scheduler.py`** | **Timeline Management**: Hours-based scheduling that handles work crunch, leave, and deadline shifts with full rollback support. |
| **`orchestrator.py`** | **Execution Engine**: Manages stage transitions with ingestion retries and generates a comprehensive run manifest (hashes of inputs/plans). |
| **`monitoring.py`** | **Observability**: Continual learning triggers and drift detection across pipeline runs. |
| **`rbac.py`** | **Security**: Role-Based Access Control for field-level visibility in generated reports. |

---

## 🗺️ Architecture Diagram

```mermaid
graph TD
    subgraph "Ingestion & Validation"
        A[JSON Cases] -->|Retry Reader| B[Orchestrator]
        B -->|Quality Gates| C{Validation}
        C -->|Fail| D[Quarantine Zone]
        C -->|Pass| E[Silver Tier - Employee Record]
        B -->|Audit| F[Audit Log jsonl]
    end

    subgraph "Feature Engineering"
        E -->|Compute| G[Feature Store]
        G -->|Skew Check| H[Warehouse Store]
    end

    subgraph "Planning & Scheduling"
        G -->|Input| I[Planner]
        I -->|Vector Search| J[Catalogue]
        I -->|Topological Sort| K[Schedule Engine]
        K -->|Draft Plan| L[OLTP Store - SQLite]
    end

    subgraph "Event Handling"
        M[Schedule Events] -->|Event Bus| N[Schedule Listener]
        N -->|Diff & Rollback| K
        K -->|Updated Plan| L
    end

    subgraph "Reporting & Monitoring"
        L -->|Render| O[before_after.md]
        L -->|Export| P[Run Manifest]
        H -->|Analyze| Q[Drift Monitoring]
    end
```

---

## ⚙️ Concept of Operations (CONOPS)

1.  **Data Ingestion & Quality Guardrails**: The pipeline begins by ingesting raw employee records. Every record is passed through "Quality Gates" that scrub PII, validate role requirements, and ensure data consistency. Malformed records are isolated in **Quarantine** to prevent pipeline pollution.
2.  **Point-in-Time Feature Computation**: Valid records are transformed into features. This stage uses a unified code path for both initial planning and later updates to prevent "training-serving skew." Features are strictly isolated from capacity data (like leave) to maintain objective fitment scoring.
3.  **Prerequisite-Aware Planning**: The **Planner** uses the module catalogue and a vector-based fallback to select the most relevant learning modules. It then performs a topological sort to ensure that skills are learned in the correct sequence (e.g., Docker before Kubernetes).
4.  **Dynamic Timeline Adjustment**: Once a plan is active, the system listens for real-world events (Work Crunch, Medical Leave, Deadline Changes). The **Schedule Engine** applies these disruptions, shifting the timeline while maintaining the integrity of the learning path and generating a versioned "Diff."
5.  **Continuous Monitoring & Human Sign-off**: Every run is hashed for reproducibility. The system monitors for "drift" (changes in population statistics) and generates a draft report. These reports are final only after a human manager/SME reviews and signs off.

---

## 🛡️ Analysis & Complete Coverage

This prototype is designed to exceed standard pipeline requirements by addressing complex real-world constraints:

### 1. Robust Quality Gates
Every input record passes through 7 distinct validation families in `quality.py`. 
- **PII Protection**: Free-text PII results in immediate quarantine. Structured phone numbers are dropped (data minimization), and names/emails are masked.
- **Leakage Prevention**: Fitment features are computed via functions that cannot access capacity inputs (e.g., leave or crunch status), ensuring unbiased evaluations.

### 2. Intelligent Scheduling
Unlike static calendars, our `scheduler.py` handles dynamic disruptions:
- **Event Semantics**: Disruptions (Leave, Crunch) take effect the Monday following receipt.
- **Idempotency**: Re-processing the same events does not corrupt the timeline.
- **Topological Ordering**: Modules are strictly scheduled after their prerequisites, ensuring a valid learning path.

### 3. Reproducibility & Audit
Every run generates a unique `run_id` based on a hash of inputs, versions, and the `as_of` date. 
- **Run Manifest**: Logs every input hash and resulting plan hash.
- **Audit Trails**: `audit.jsonl` provides a high-fidelity record of every decision made by the orchestrator.

---

## 💡 Design Decisions

- **Human-in-the-loop**: All plans are marked `DRAFT_PENDING_REVIEW`. The system never makes autonomous promotion or hiring decisions.
- **Monday-Start Rule**: All learning modules and schedule changes align to the start of the week for consistency.
- **Strict Quarantine**: If a record is malformed or contains sensitive PII that cannot be safely scrubbed, it is moved to `quarantine/` and excluded from the Silver tier.
- **Leave/Crunch Neutrality**: These events change the *timing* but never the *content* or *rubric* of the learning plan.

---

## ⚠️ Known Limitations

- **Storage**: Uses a lightweight SQLite/File-system hybrid. Production would require a distributed database and a real Vector Store (e.g., Pinecone/Milvus) instead of the current hashed bag-of-words implementation.
- **PII Detection**: Currently regex-based. Production should use NER (Named Entity Recognition) models.
- **Event Bus**: In-process queue; would be replaced by Kafka/RabbitMQ in a scaled environment.
- **Drift Baseline**: Requires multiple runs to establish a meaningful baseline; initial runs will report `NO_BASELINE`.

---

## 📊 Sample Output
A detailed comparison of plans before and after schedule disruptions can be found in `SAMPLE_OUTPUT.md`.

---
*Created for BITS AAS Assignment I.*
