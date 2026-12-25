# Chronological zone detection

The implementation lives in backend/app/zones. Each timeframe is evaluated independently on the eligible prefix. Every source bar must close by the common UTC cutoff. An overdue frame is excluded from current confluence. The bar's opening instant locates the pivot and the final right-hand close timestamps confirmation.

## Algorithm

1. Compare a candidate high to the preceding L highs and the next R highs once all are known. Require strict superiority on the left and allow equality on the right. Reverse for lows. This selects the first point on a plateau. An equal flag also compares with the preceding accepted same-kind pivot within 0.05 confirmation ATR.
2. On each side measure the largest distance from the pivot to the opposite candle extreme. Prominence is the lesser side's excursion. Require at least 0.35 Wilder ATR14 at confirmation. Major starts at 1.5 ATR. Other accepted pivots are minor. Zero or missing ATR contributes nothing.
3. For each role retain unassigned candidates within 120 bars. For a new pivot, sort the pool by price. Scale epsilon by the pool median of confirmation ATR. In one dimension a binary search finds every neighbor in the inclusive radius. DBSCAN core points have at least the requested touch count including themselves. Connected core intervals are merged and ambiguous borders assigned to the lower-price component first. The deterministic baseline instead starts a new group when the distance from the group's first price exceeds the radius.
4. Split either output if its raw span would exceed (width − 2 padding) times the pool scale. Recheck the width against the group's median ATR. Reject weak fragments. Require an intervening close at least departure × group ATR away on the original side between accepted anchors. The new pivot must be an accepted anchor. Disallow same-role overlap with a tracked band on the same frame.
5. Lower and upper edges are the lowest and highest independent prices extended by padding × group ATR. The representative is the median independent price. This adapts to formation volatility. Edges are frozen at confirmation to preserve evidence. The ID contains method, frame, original role, first pivot time and confirmation time. Compare IDs within the same broker, mode and parameter set.

## State transitions

A latent Candidate becomes Confirmed on the last necessary pivot confirmation. It cannot affect any earlier snapshot. Later bars move the band to Active or Approaching within the approach radius on its original side. An overlap is Testing. Wick penetration with a close back inside or a departure on the original side can produce Rejected. Consecutive hits cannot add independent touches. A separate departure close must rearm the band.

A resistance close beyond upper + buffer × ATR becomes Breakout pending. A support close below lower − buffer × ATR becomes Breakdown pending. The next close must exceed its own buffered threshold to become Broken. Otherwise the attempt is rejected as failed. A broken role is suspended. A return within the retest window yields Retested, possibly on the first subsequent candle. A departure on the opposite side produces Role reversed. A buffered reclaim or timeout produces Invalidated. A band older than expiry bars since contact expires. Identical consecutive states are suppressed. Each transition carries candle OHLC, ATR, buffer, bounds, role, timestamp, old and new states, reason and invalidation text.

## References and settings

The rolling high and low cover 20 completed bars. A span within three current ATR also qualifies as a consolidation range. Two grid prices bracket the latest close at ten-dollar intervals. Confirmed Fibonacci levels come from Phase 3. References carry no scores. For calendar levels, ZONE_VERIFIED_DAYS is an optional JSON mapping of broker to independently verified local ISO dates. Leave it unset without dated evidence. The previous scheduled session needs a verified full grid. The previous Monday–Sunday week requires all seven approved dates and exact coverage of every scheduled minute.

Default ZONE_POLICY is a JSON object. Set only overrides in the private environment and restart. Configuration keys and defaults follow.

```json
{"left":2,"right":2,"prominence":0.35,"major":1.5,"epsilon":0.55,"width":1.1,"padding":0.15,"departure":0.45,"buffer":0.25,"approach":1,"nearby":4,"touches":2,"expiry":120,"retest":12,"lookback":20,"step":10}
```

For n bars, p confirmed pivots, a tracked zones and k candidates, scanning costs O(n(L+R+a)). Each new pivot costs O(k log k) for sorting and range searches plus at most a candidate horizon of price checks for departures. Pairwise confluence costs O(a²) across the frames. History and event retention require memory proportional to bars, candidates and emitted transitions. Large research runs cost more than strict mode.

## Viva questions

**Why split DBSCAN clusters?** Density reachability can connect distant extremes through intermediate prices. A hard diameter constraint prevents that chain from defining a wide band.

**Why delay a pivot?** The right-hand observations do not exist at the extreme's opening time. Delaying confirmation keeps the earlier prefix invariant.
