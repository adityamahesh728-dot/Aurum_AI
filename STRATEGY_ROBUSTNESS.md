# R10.1.0 · Strategy Robustness

**Historical simulation only. No configuration earned a research-candidate classification.** The full comparison used 113 of 144 predeclared run slots. No parameters were selected, optimized or deployed. This previously inspected month is development evidence.

[Local preview](http://127.0.0.1:5181/#robustness) · [Integrated page after restart](http://127.0.0.1:5173/#robustness) · [Protocol](ROBUSTNESS_PROTOCOL.json) · [Losses](LOSS_ATTRIBUTION.md) · [Elapsed time](HOLDING_PERIOD_ANALYSIS.md) · [Portfolio](PORTFOLIO_SIMULATION.md) · [Stability](PARAMETER_STABILITY.md) · [Uncertainty](STATISTICAL_ROBUSTNESS.md)

## Reproducible boundary

The protocol was committed at 4aa1d15 before additional comparisons. Its SHA-256 is 5b91ee941552b226c09353e32cb38cd8e98da86f4665ac4ba415144a5ba35b6b. Source and study checks reject changes to the pinned S9.1 dependencies, BT10.1 engine digest, strict source archive or signed evidence. The inputs are the three development runs from d74eb0a published at 63c4371. Strategy evidence spans 23 November through 22 December 2026 21:00 UTC. The frozen archive includes earlier initialization. No protected, prospective, synthetic or research observations contribute to these comparisons.

```text
Pinned snapshots → independent ledger checks → first-detection ages
                                        ↓
S9.1 confirmations → fixed experiments → BT10.1 execution → matched outcomes
                                        ↓
             sequence intervals → classifications → local dashboard and exports
```

Run from the repository root using the original local studies and calendar.

```sh
.venv/bin/python -m scripts.check101
.venv/bin/python -m scripts.ages101
.venv/bin/python -m backend.app.robustness.study
```

The last command rebuilds derived R10.1 reports under ignored data/backtests/robustness. It never updates the published runs. A checkout without those private evidence files cannot recreate this study automatically. The GET routes /api/robustness and /api/robustness/csv serve the saved JSON and flat CSV. JSON also includes per-sequence totals and observed-bar equity paths. CSV has 1,254 rows including strategy, horizon, filters and descriptive subgroups. Strategy selection affects the upper breakdown. Lower comparisons are labeled frame-wide.

## Independent review

- Checked 3,275 signal keys, 2,981 entered simulations and 2,943 settlements against archived reference A. The arithmetic audit checked uniqueness, next opening versus availability, continuity, per-direction overlap, signed entry, positive initial risk, rounded 2R boundaries, cash deductions, realized drawdown and occupied bars. The three totals reproduce within floating point tolerance. Original cost and settlement fields remain unchanged.
- Historical availability is a reconstructed market clock. There is no proof of simultaneous receipt or actual fill. At zero delay the next candle can share the previous candle's close epoch. Its index must differ. The opening price is never used by the strategy filters.
- Bid paths are assumed. Long entries and short exits pay the spread. Both sides incur adverse slippage. Crossing opens precede candle extrema. Reconciled M1 children resolve ordering where possible. Ambiguity uses the adverse bound with the favorable result retained separately. Trailing changes follow a completed close. Unknown gaps and rollover censor the path. Intrabar excursion estimates on exit bars are bounds.
- Two gross measures are valid for different questions. A cost-free rerun changes entry, normalized risk, barriers and sometimes occupancy. Same-path gross removes costs on the modeled path and supplies the accounting bridge. See LOSS_ATTRIBUTION.md.
- The original optional pool can fall through to a lower-ranked hypothesis if a higher-ranked future fill is rejected. The new portfolio commits to one decision at confirmation and cannot substitute a different signal based on the next open. The original independent-sleeve results did not use the pool. Published exposure is union-of-bars exposure, and drawdown is realized only. Neither measures simultaneous open risk.
- BT10.1's general API limits horizons to 100 bars. The isolated sensitivity adapter accepts exactly the registered elapsed caps only. It reuses the settlement kernel and continuity checks. Custom percentage barriers reuse the structural-target branch with a target computed from the actual hypothetical fill after selection. Tests compare the 1% case to the original C formula.

## All 15 original rules

The table shows conservative settled count, net R and evidence label for the original eight-bar A control. Small positive totals are retained. No annualization or account currency is implied.

| Rule | M15 | M5 | M1 |
| --- | --- | --- | --- |
| Trend pullback | 5 / 5.26 / INSUFFICIENT DATA | 10 / -4.39 / INSUFFICIENT DATA | 64 / -19.06 / HISTORICALLY NEGATIVE |
| EMA continuation | 0 / — / INSUFFICIENT DATA | 0 / — / INSUFFICIENT DATA | 4 / -1.18 / INSUFFICIENT DATA |
| Momentum continuation | 20 / 1.89 / INSUFFICIENT DATA | 66 / -8.45 / HISTORICALLY INCONCLUSIVE | 357 / -20.05 / COST SENSITIVE |
| Breakout and retest | 8 / -0.74 / INSUFFICIENT DATA | 37 / -5.86 / HISTORICALLY INCONCLUSIVE | 145 / -24.77 / HISTORICALLY INCONCLUSIVE |
| Triangle breakout | 0 / — / INSUFFICIENT DATA | 9 / 5.45 / INSUFFICIENT DATA | 29 / -6.04 / INSUFFICIENT DATA |
| Range breakout | 9 / -5.96 / INSUFFICIENT DATA | 39 / -2.18 / HISTORICALLY INCONCLUSIVE | 180 / -30.33 / HISTORICALLY NEGATIVE |
| Support / resistance rejection | 134 / -14.19 / HISTORICALLY INCONCLUSIVE | 276 / -3.30 / COST SENSITIVE | 5 / -0.96 / INSUFFICIENT DATA |
| Double top / bottom | 6 / -0.12 / INSUFFICIENT DATA | 22 / 0.79 / INSUFFICIENT DATA | 78 / -4.41 / COST SENSITIVE |
| CHoCH and BOS reversal | 0 / — / INSUFFICIENT DATA | 7 / 0.23 / INSUFFICIENT DATA | 13 / -1.39 / INSUFFICIENT DATA |
| Bollinger reversion | 3 / -2.30 / INSUFFICIENT DATA | 17 / 0.31 / INSUFFICIENT DATA | 80 / -1.02 / COST SENSITIVE |
| Liquidity sweep reversal | 2 / 1.59 / INSUFFICIENT DATA | 11 / 0.85 / INSUFFICIENT DATA | 47 / -5.79 / HISTORICALLY INCONCLUSIVE |
| Fair value gap retracement | 37 / -2.57 / HISTORICALLY INCONCLUSIVE | 149 / -11.33 / HISTORICALLY INCONCLUSIVE | 884 / -59.21 / COST SENSITIVE |
| Order block retracement | 3 / -2.61 / INSUFFICIENT DATA | 20 / 0.43 / INSUFFICIENT DATA | 167 / -17.90 / COST SENSITIVE |
| London breakout | 0 / — / INSUFFICIENT DATA | 0 / — / INSUFFICIENT DATA | 0 / — / INSUFFICIENT DATA |
| New York breakout | 0 / — / INSUFFICIENT DATA | 0 / — / INSUFFICIENT DATA | 0 / — / INSUFFICIENT DATA |

Across 45 frame/rule cells, 29 were insufficient, eight inconclusive, six cost sensitive and two historically negative. The two historical negatives were M1 trend pullback and range breakout. M15 pullback and sweep had only five and two settlements. M5 triangle had nine. Momentum changed sign across frames. The M5 double pattern's +0.79R came from 22 settlements. No positive cell met the promotion criteria.

## Verification

478 Python tests and 14 prior browser tests passed. The additional Chrome check exercised the saved study, frame and strategy selection, regime breakdown, cooldown changes, links and viewport width at 1440 and 390 pixels. Backtesting, strategy and ML Lab checks also passed. A pre-existing Starlette TestClient deprecation warning remains.

The JSON download was compared with the stored report. Strategy totals reconciled to each control's closed counts, same-path gross, spread, slippage, commission and net. Every filter satisfies original = retained + excluded and entered = retained + newly admitted. Portfolio decisions plus skipped signals equal the independent opportunity count. Ending realized equity matched each portfolio total. The cost diagnostic still requires terminal-side compilation and execution.
