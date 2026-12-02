# ADR-0004: Vector store and embeddings with a deterministic fallback

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-12, AIR-05, NFR-01, NFR-06

## Context
JDs, rubrics, PoC guides, module descriptions and ad hoc documents need semantic retrieval,
for example to match a PoC brief's "serverless event ingestion" to modules. Runs must be
reproducible and work offline.

## Options considered
1. LanceDB (embedded) with a local sentence-transformers model (`all-MiniLM-L6-v2`).
2. ChromaDB (embedded).
3. pgvector or Qdrant in Docker.
4. TF-IDF with cosine similarity (scikit-learn) only.
5. Hashed bag-of-words (as in the spike).

## Decision
Option 1 as the primary store, with option 4 as a deterministic fallback selected by config
(`VECTOR_BACKEND=lancedb|tfidf`). The demo default is whichever passes the retrieval test
(hit@3 at least 0.8 on gold) reliably on both laptops.

## Consequences
- The model is downloaded at setup (about 90 MB) and never bundled.
- Embedding model name and version are recorded in the run manifest.
- Exact skill-ID matching is always tried first; retrieval is a fallback and a ranking signal.
