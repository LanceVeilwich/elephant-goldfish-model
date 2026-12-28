# Parlamento v2.0 prototype

This additive Python module is a deterministic ledger for the deliberation phase, not an agent runtime. No upstream EGM files are changed.

Integration point: collect individual outputs in the direct dispatch path of egm-review-loop Step 2.2 before consolidation and Step 2.3 resolution. Preserve original reports, format-module scope and deterministic checks. Reuse egm-resolve only with its approval gates. The existing EGM convergence rules remain unchanged until an explicit Parlamento adapter is implemented.

Native adapter pending: verify fresh-context capability per docs/codex.md, dispatch reviewers, retain raw reports and provenance, distribute frozen snapshots, collect revisions and questions, then hand off to Elephant. No native agent means stop; separately labeled same-context critique requires explicit consent. Never represent ledger entries as proof of independent execution.

Current limitations: in-memory only; no immutable storage, report schema, evidence verification, model selection, retry/budget tracking, or native dispatch. The approval gate trusts caller-supplied audit and evidence fields; it is not a security boundary. Do not use for production approval.

Run prototype tests from repository root: python -m unittest discover -s parlamento/tests
