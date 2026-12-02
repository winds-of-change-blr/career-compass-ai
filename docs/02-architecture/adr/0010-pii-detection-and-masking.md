# ADR-0010: PII detection and masking

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-20, FR-23, NFR-04

## Context
Inputs include names, emails, phones and, in Case 4, an Aadhaar number in free text. DPDP needs
data minimisation and protection of personal data.

## Options considered
1. Regex detectors plus validators (Aadhaar Verhoeff checksum, PAN pattern, Indian and international phone, email) and a name list from the record itself.
2. Microsoft Presidio with spaCy NER.
3. LLM-based redaction.

## Decision
Option 1 as the default, with Presidio as an optional detector behind the same interface.
Structured PII fields are dropped (phone) or pseudonymised (employee ID) or masked (name, email)
into Silver. Free text with high-risk identifiers (Aadhaar, PAN, health terms) is quarantined
rather than guessed at.

## Consequences
- Deterministic and explainable for the demo; recall limits of regex are stated in the report.
- A PII scan over Silver, OLAP and outputs is part of the acceptance tests (NFR-04).
