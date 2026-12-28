# Host-neutral orchestration prototype

The adapter accepts an injected backend; it does not ship a native Codex or ChatGPT binding. FakeHost tests are simulations only. The host must implement EGM persona and standard resolution, scope checks, native fresh-context dispatch, task completion verification and actual token limits. A boolean capability declaration is not independent proof.

Session checkpoints retain multiple rounds, drafts, task outputs and conservative token reservations. Pending calls block replay after interruption; host reconciliation and retry are not yet implemented. Storage is trusted single-writer local JSON, not encrypted or tamper-proof. Do not publish session files. The budget counts reserved tokens and calls, not measured billing; it excludes work outside the adapter. Dispatch is sequential. Round initiation is manual; critical-only reopening, synthesis, independent closure and EGM Resolve approval integration remain pending. No upstream files modified.

Run: python -m unittest discover -s parlamento/tests -v
