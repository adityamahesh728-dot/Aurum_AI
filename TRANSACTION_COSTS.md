# Modeled price costs

All distances are XAUUSD price units. The default spread proxy S is the greater of 0.15 and the median of the last 60 scoped M1 candle spreads converted using 0.01 per point through confirmation. Hold S constant on the simulated path. This is a scenario assumption. Aggregated minimum spreads are never used as execution observations. Commission F = 0.08 round trip and adverse slippage D = 0.02 per side are explicit illustrative settings, without broker verification.

| Scenario | Spread | Per-side slippage | Round trip |
|---|---:|---:|---:|
| Gross counterfactual | 0 | 0 | 0 |
| Reference | S | D | F |
| Elevated spread | 2S | D | F |
| Elevated slippage | S | 3D | F |
| Combined adverse | 2S | 3D | F |

Gross counterfactual reruns the whole path. Changing the entry changes risk and boundaries. Same-path gross strips the price costs from the reference exit. Net = s × (exit fill − entry fill) − F − verified financing. Charges = same-path gross − net. A flat bid of 100 with S=0.15 gives long entry 100.17 and sale 99.98. After F the result is −0.27. Short entry 99.98 and cover 100.17 produce the same loss. The spread is charged once.

Unknown rollover causes censoring, including paths broken by a session gap. The public study has no overnight financing override. Monetary P&L, leverage, lot sizing and account currency conversions remain disabled. Optional initial equity uses abstract risk units.

Break-even uniform round-trip price cost holding fills and risk distances fixed equals sum(gross R) / sum(1 / initial risk). A negative result means even a free path loses. This sensitivity does not model changed fills.

**Viva — Why two gross totals?** One isolates the accounting deduction. The other allows different executable barriers to alter which positions settle.
