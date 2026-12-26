# Dynamic orchestration

POST /api/assistant/agents uses the existing validated assistant question and context. The optional enhancement flag has no effect on this route. Unsupported input or a missing required cutoff produces a clarification via HTTP 422. The parser can resolve follow-ups against the supplied topic, rule and level context. Arbitrary text cannot name a callable.

The orchestrator builds typed tasks in dependency order. Independent tasks execute in waves with two active specialists per request. Strategy consumes available technical, structural and pattern outcomes. Risk observes the completed upstream findings. The critic can require a fresh derivation from the same snapshot, including downstream tasks. No result may bypass review.

| Request | Plan between orchestration and final verification |
|---|---|
| Current spread | Risk with the direct quote reader |
| Full briefing and matches | Technical, structure and pattern in bounded waves, then strategy and risk |
| Conflicting trends | Technical including frame comparison, then risk |
| Historical accuracy | Research with registry and metrics only |
| Replay structure and patterns | Structure and pattern, then risk without a quote |

Specialists have six attempts each and share 48 cost units. Each tool costs one or two units. A request shares the assistant's three admission slots. Full capacity returns 429. A two-thread pool with four outstanding reads keeps blocking reads off the event loop. Disconnection cancels the awaiting task. Already running synchronous work can finish, retaining its slot until completion. The API deadline is 15 seconds. Individual projections have one second and report reads three seconds. Initial snapshot capture falls under the request deadline. Two revisions are allowed.

The orchestrator records failed calls. A specialist then reevaluates its objective. For example, if development reports are absent, research may inspect aggregate forward health and explicitly leave historical accuracy unresolved. It cannot substitute prospective counts for accuracy. An unavailable quote blocks the market conclusion. The original chat route remains available for non-agent workflows.
