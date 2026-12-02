# ADR-0009: Rules and retrieval for planning; LLM only for extraction

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-14, FR-28 to FR-30, AIR-04 to AIR-06

## Context
Plan generation is a constrained ordering problem (gaps, prerequisites, capacity, deadline) that
must be explainable, reproducible and fair. Extracting claims from free text (Week-1 notes, PoC
briefs, transcripts) is a language problem where an LLM genuinely helps.

## Options considered
1. LLM drafts the whole plan and rubric.
2. Rules, scoring and retrieval for planning and rubrics; LLM optional for claim extraction only.
3. No LLM at all.

## Decision
Option 2. The LLM, when enabled, only returns JSON claims validated against the `Claim` contract.
Prompts are versioned files in `config/prompts/`, responses are cached by
`sha256(prompt_version + model + input)` and committed for the demo, and the rule extractor is
the fallback. The LLM never selects modules, sets thresholds or changes dates.

## Consequences
- Plans are deterministic and testable; the AI story is extraction plus retrieval plus constrained planning.
- With the cache, the demo is reproducible and offline even when the LLM path is "on".
- A future option is an LLM that drafts rubric descriptors for human editing, behind the same safeguards.
