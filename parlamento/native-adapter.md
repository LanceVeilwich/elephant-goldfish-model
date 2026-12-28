# Native EGM adapter design (not implemented)

Use direct dispatch at egm-review-loop Step 2.2 before aggregation. Preserve format resolver, active scope, read-only context, deterministic checks and egm-resolve human gates. Do not alter upstream convergence semantics.

Host contract: inspect actual native tool schema; require fresh-context support (fork_context false or fork_turns none where exposed), readable bundled personas and standards, writable private scratch, and verified completion results. If unavailable, block native execution. Never invent tool names or model changes.

For each reviewer: dispatch only frozen V0, authorized scope and evidence, persona and standard; record host task ID, actual model if exposed, completion status and raw report. Retry once on failure, then mark not run and block exchange. Probe parent-only marker leakage separately from instruction and filesystem isolation. Do not expose other reports during blind phase.

After all reports, save checkpoint; distribute identical report snapshot to each reviewer in a fresh context with its own original report. Collect revisions and reasons, preserve original IDs and dissent. After all revisions, collect at most three directed questions per reviewer; route to recipient and collect responses. Save after each accepted transition. Do not resume a pending host task by assuming it completed; reconcile actual task status first.

Before synthesis, seal debate, retain all raw reports and map every original finding to disposition. Pass consolidated findings and deterministic checks to Elephant; preserve EGM human approval and write boundaries. Require independent closure evidence for critical findings; the prototype gate alone is insufficient.

Checkpoints are local trusted single-writer files, not tamper-proof or encrypted. Use a private scratch directory outside format-managed paths and repository publication; never commit real session data. Current storage covers one round only, not full session manifests, host task IDs, concurrency or budget. Native integration tests remain required.
