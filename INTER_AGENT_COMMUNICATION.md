# Mediated evidence messages

The in-process hub validates sender and recipient, request and snapshot IDs, event time, status, message category, bounded payload and evidence references. One endpoint must be the orchestrator. Task dependencies control which completed findings a policy receives. Messages are an audit trace of actual assignments and returned values. Tool results are referenced by ID to avoid repeating large payloads.

```mermaid
sequenceDiagram
  participant O as Orchestrator
  participant T as Technical
  participant B as Blackboard
  participant R as Risk
  participant C as Critic
  participant W as Reporter
  O->>T: Assign trend comparison
  T->>O: Request trend and momentum
  O->>B: Validate role and project evidence
  B-->>O: Immutable receipts
  O-->>T: Evidence response
  opt Opposing observations
    T->>O: Request frame evidence
    O-->>T: Scoped frame receipt
    T-->>O: Disagreement and references
  end
  T-->>O: Finding or abstention
  O->>R: Check quality and contradictions
  R-->>O: Risk finding or block
  O->>C: Verify source and claims
  loop At most two revisions
    C-->>O: Revision request
    O->>T: Recheck original evidence
    O->>R: Repeat dependent review
    O->>C: Verify revised findings
  end
  C-->>O: Final verdict
  O->>W: Release permitted findings
  W-->>O: Cited answer or withholding
```

The UI distinguishes QUEUED, RUNNING, WAITING_FOR_EVIDENCE, COMPLETED, ABSTAINED, BLOCKED and FAILED. Failure of one tool need not fail a task. The record contains no hidden reasoning.
