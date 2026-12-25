# Historical inventory · dry run

Canonical UTC open through last close (exclusive). Counts are unique closed verified bars. Series split at every discontinuity. Gaps include unverified closures. No claim that each elapsed minute was tradable.

|Frame|First|End|Unique|Sequences|Gaps|Gap minutes|Repeated values|Large moves|
|---|---|---|---|---|---|---|---|---|
|M1|2026-11-22 23:00:00+00:00|2026-12-24 18:45:00+00:00|31380|24|23|14445|0|0|
|M5|2026-11-22 23:00:00+00:00|2026-12-24 18:45:00+00:00|6276|24|23|14445|0|0|
|M15|2026-11-22 23:00:00+00:00|2026-12-24 18:45:00+00:00|2092|24|23|14445|0|0|
|H1|2026-11-22 23:00:00+00:00|2026-12-24 18:00:00+00:00|521|24|23|14520|0|0|
|H4|2026-11-23 02:00:00+00:00|2026-12-24 18:00:00+00:00|117|24|23|18780|0|3|
|D1|None|None|0|0|0|0|0|0|

Backfill batch metadata 54 files, 347253 records, 342953 inserted, 4300 duplicate overlaps. Readiness archive aggregate metadata only.

|Broker month|Archive acquired|Verified|Research incl protected|
|---|---|---|---|
|2025-12|8783|0|8783|
|2026-01|28810|0|28810|
|2026-02|27180|0|27180|
|2026-03|30062|0|30062|
|2026-04|27720|0|27720|
|2026-05|27631|0|27631|
|2026-06|28860|0|28860|
|2026-07|30179|0|30179|
|2026-08|27720|0|27720|
|2026-09|28946|0|28946|
|2026-10|29334|0|29334|
|2026-11|27555|7755|19800|
|2026-12|20173|20173|0|

Archive yearly acquired {'2025': 8783, '2026': 334170}. Canonical monthly by UTC open, all in 2026.

- M1 {'2026-11': 7815, '2026-12': 23565}
- M5 {'2026-11': 1563, '2026-12': 4713}
- M15 {'2026-11': 521, '2026-12': 1571}
- H1 {'2026-11': 129, '2026-12': 392}
- H4 {'2026-11': 28, '2026-12': 89}
- D1 {}

Frozen archive spans 2025-12-22 07:13 through 2026-12-22 07:12 broker time. 27928 verified overlap, 315025 research-only including 67049 protected and 247976 unprotected. Zero quarantined or confirmed conflicts per the frozen metadata. 279 sequences with 237 recurring boundaries, 21 unresolved intervals and 20 unexpected gaps. Stable identity is broker/symbol/frame/wall time within the archive and UTC open in canonical storage. Never add the two overlapping counts.

For canonical frames acquisition equals unique verified count. The primary key disallows duplicate stored opens. Zero staged, protected or quarantined rows in these scoped counts. Derived bars are separate from native observations. No independent protected higher-frame population is declared. Repeated values compare all seven fields. Large moves exceed 2% between consecutive stored closes including gaps. Review flags retain prices. Training and evaluation eligibility are publication-specific, see ML_DATA_SUFFICIENCY.md and HISTORICAL_EXPANSION_PLAN.md.
