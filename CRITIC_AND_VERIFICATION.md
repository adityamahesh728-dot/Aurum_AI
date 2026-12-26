# Critic and verification

The critic reprojects receipts from source data, checks role, timeframe, mode, identity and clock, checks references for duplication, and recomputes ask minus bid. It checks rule-score bounds and replay contamination. It rederives a deterministic finding from the validated receipts and compares the complete record including conflicts and missing fields. This can detect tampered output. A common upstream calculation or shared policy bug can still survive.

| Verdict | Release policy |
|---|---|
| ACCEPTED | Release scoped findings with uncertainties |
| REVISION_REQUIRED | Rebuild affected roles and dependants against the original observations |
| INSUFFICIENT_EVIDENCE | Expose supported partial observations and limitations only |
| BLOCKED | Withhold analytical conclusions. A validated risk block may explain the dated evidence |

The isolated test suite changes a technical summary to an incorrect ADX and an unsupported certainty percentage. One corrupted attempt is repaired. Repeated corruption exhausts two revisions and blocks release. Changing a receipt timeframe triggers revalidation. Inconsistent quote arithmetic is blocked immediately. These tests inject faults only in memory.

Conflicting observations do not require a forced consensus. A verified observation of disagreement can be accepted without supporting a directional recommendation.
