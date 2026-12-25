# Transport diagnosis

The prior 952e05 log recorded six-second loopback socket read timeouts at epochs 1798134505.932 and 1798135009.665. Slot 277 also took 6.059 s for health requests. Slots 41, 117, 189, 278 and 324 captured unhealthy messages. Every sampled operations state was healthy. No evidence of a web PID change or large sampled clock divergence. The sampler is independent of browser suspension. The socket timeout explains reconnection. No previous per-stage traces isolate DB wait, resource contention, OS scheduling or loop delay. A correlated slow HTTP request suggests shared contention is possible.

The prior async generator used worker threads for SQL, but the history fetch after a candle change was outside the three-second heartbeat wait. Phase 16 moves both reads into that wait, emits honest disconnected payloads during delays and subtracts work time from the one-second sleep. A history gap without a canonical window now starts a new stream. Slow synchronous database calls can still outlive coroutine cancellation. No eligibility or test threshold change.

Private rotating data/ops12/transport16.log records connection ID, resume indication, generation, sequence, ASGI send completion, last successful send and cancellation when observed. A send completion is not a client acknowledgement. Browser receiptLog retains the last 180 IDs, arrival times, sequence classifications and client recovery durations in memory. EventSource errors cannot identify a physical network cause. Reload removes the client history. The independent HTTP sampler has its own reconnect and timeout evidence. No quote payloads in the new transport log.

## 25 December 2026 · fresh runs

The user stopped d3fcf5 after 15 recorded samples on December 24. It has no final summary and was excluded. The two new locked observations used the unchanged 14.1 acceptance criteria.

|Local artifact prefix|Elapsed / wall seconds|Recorded / expected|Healthy|Degraded|Missing|Events|Reconnects|Max gap s|
|---|---|---|---|---|---|---|---|---|
|122c01|900.001 / 900.005|90/90|0|90|0|899|0|1.1605|
|1ef92a|3600.006 / 3599.975|360/360|0|360|0|3596|0|1.7866|

Both failed. All 4495 payloads failed health. The latest tick remained December 24 23:00:02 UTC and the last stored close was 18:45 UTC. There were 60 and 238 distinct sampled heartbeat timestamps respectively. PostgreSQL was healthy throughout. Only degraded, feed and unhealthy payload flags appeared. No monitored PID loss, restart or missing sample. The stale market path saw no new M15 origins or deadline failures. This cannot test active candle turnover. Christmas closure is plausible but unconfirmed. Verify the broker's holiday notice, fresh terminal quotes and completed candles on reopening, then repeat both windows during active quotes. Investigate the earlier missing interval independently from the current holiday.
