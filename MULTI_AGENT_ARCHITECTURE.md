# Local multi-agent market intelligence

Open **Agent Activity** in the Assistant or the Overview briefing. Enter a question and choose **Run analysis**. The action explicitly starts a new capture using the displayed frame, mode and optional cutoff. It does not retroactively validate an earlier chat answer. The normal conversation still uses its original endpoint. No generative model, remote service or separate agent process is required.

The agents are deterministic, goal-directed policies. The shared [contracts](backend/app/agents/contracts.py) describe assignments, actions, evidence, findings, verification and results. The [scheduler](backend/app/agents/engine.py) handles dependencies and bounded feedback. [Specialists](backend/app/agents/policies.py) decide what to request from [local tools](backend/app/agents/tools.py) using the observations already received.

```mermaid
flowchart TD
  UI["Workspace / Assistant"] --> O[Orchestrator]
  O --> N[Existing NLP and cutoff guards]
  N --> D[Typed task graph]
  D --> T[Technical analysis]
  D --> S[Market structure]
  D --> P[Pattern recognition]
  D --> M[ML research]
  T & S & P --> G[Strategy evaluation]
  G --> K[Risk assessment]
  K & M --> C[Critic and verification]
  C -->|revision| O
  C -->|reviewed or withheld| W[Report generation]
  W --> UI
  O <--> B[Request blackboard]
  B <--> A[Allowlisted projections]
  A --> L[Closed bars / atomic quote / authorized reports]
```

This diagram shows possible relationships. A particular plan includes only relevant roles. Agent Activity renders the actual completed trace, including failed attempts, rather than an animation or a live stream. The system supports read-only evidence review. It cannot place orders, change strategy parameters or train models.

- [Scheduling and resource budgets](AGENT_ORCHESTRATION.md)
- [Policies](AGENT_POLICIES.md) and [tool contracts](AGENT_TOOL_REGISTRY.md)
- [Communication](INTER_AGENT_COMMUNICATION.md) and [memory](AGENT_MEMORY.md)
- [Verification](CRITIC_AND_VERIFICATION.md) and [measured evaluation](AGENT_EVALUATION.md)
