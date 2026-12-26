# Read-only tool registry

The 19 registered projections have typed Call and Receipt envelopes. Each entry specifies a description, roles, access group, timeout, cost and withholding policy. A call carries a role, exact tool ID and snapshot ID. Receipt values are canonical JSON objects containing only the selected source fields. Individual financial fields follow existing service contracts. The agent endpoint has no tool-name or SQL parameter.

| Tools | Authorized roles |
|---|---|
| quote, quality | Risk |
| trend, momentum | Technical |
| volatility | Technical, risk |
| frames | Technical, structure, pattern, risk |
| levels | Structure, strategy |
| breaks, liquidity, scenarios | Structure |
| events | Structure, pattern |
| patterns, geometry | Pattern |
| rules | Strategy |
| costs | Research, risk, strategy |
| registry, metrics, importance, forward | Research |

A market question uses one shared closed-bar workspace capture. Most tools project already calculated fields. They do not independently rerun indicators. Spread-only requests bypass workspace computation. A research-only request avoids the market reader. Registered report families are loaded on demand at most once per request. Missing files, scope conflicts, invalid output and integrity mismatches withhold evidence. Raw shadow predictions and evaluator-only partitions have no registered tool.

Tools cannot select arbitrary paths, commands, database statements, URLs or broker actions. The renderer protocol is a future extension point. No language model is connected.
