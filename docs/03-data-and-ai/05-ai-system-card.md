# 03.5 AI System Card

A short card in the style of model and system cards, adapted to a pipeline that uses rules,
retrieval and optional LLM extraction. It is the responsible-AI summary for the report.

| Section | Content |
|---|---|
| **System** | Career Compass AI, prototype v0.x |
| **Intended use** | Draft personalised learning plans, evaluation rubrics and timelines for onboarding, promotion development and temporary stack shifts, for review by humans |
| **Intended users** | Managers, L&D partners and SME assessors; employees see their own plan |
| **Out-of-scope uses** | Hiring, promotion, probation, performance rating, compensation, termination, or ranking employees against each other |
| **AI components** | (1) Claim extraction from free text: rules, optional LLM with JSON schema, cached. (2) Retrieval of modules and rubric templates: embeddings or TF-IDF. (3) Gap scoring: transparent formulas (see 03.2). (4) Constrained planning and scheduling: deterministic algorithms |
| **Training data** | None. No model is trained on employee outcomes. Embedding model is a public pre-trained model, version pinned |
| **Inputs** | Synthetic resumes, JDs, feedback, appraisals, 360, Week-1 notes, PoC briefs, ad hoc documents, schedule events |
| **Outputs** | Draft plan with rationale, rubric per module, timeline, versioned diffs, at-risk flags and proposed mitigations |
| **Human oversight** | All outputs `DRAFT_PENDING_REVIEW`; named approver; edits and rejections logged |
| **Fairness** | Capacity data cannot affect scores, content or thresholds (AIR-03), verified by invariance tests; parity monitored across shift and leave groups |
| **Privacy** | PII masked before Silver; high-risk identifiers quarantined; RBAC; DPDP controls (see 03.1) |
| **Known limitations** | Regex PII detection can miss unusual formats; skill taxonomy is small and hand-made; retrieval quality depends on catalogue descriptions; synthetic data does not reflect real distributions; LLM extraction, when used, can miss implicit expectations |
| **Evaluation** | Gap recall and precision, plan relevance, extraction F1, prerequisite validity, quarantine precision and recall, latency, reproducibility (see 04.1) |
| **Monitoring** | Drift in JD versions, skill vocabulary, quarantine rate, slippage rate, reviewer edit rate (see 05.1) |
| **Contact** | Maintainers listed in CODEOWNERS |
