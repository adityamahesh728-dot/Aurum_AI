# Paired diagnostic

The fixed bank in [evaluate19.py](scripts/evaluate19.py) specifies the expected topics, necessary roles, service families and scenario before either arm runs. Each arm runs in its own Python process. Both reuse the same parser and an eligible December 23, 2026 replay prefix. The diagnostic overlays fictional quote values, controlled opposing trends and service failure in memory. These perturbations are software tests and carry no financial meaning. The private source data are excluded from publication.

Run from the configured development environment with authorized local inputs and aggregate research artifacts.

```sh
sh scripts/run83.sh -m scripts.evaluate19 legacy
sh scripts/run83.sh -m scripts.evaluate19 agents
```

## Results from one local run

| Measure | Existing assistant | Agent orchestration |
|---|---:|---:|
| Exact intent set | 8/8 | 8/8 |
| Exact role set, legacy proxy | 4/8 | 8/8 |
| Required task outcomes | 6/8 | 8/8 |
| Target numerical values in response | 2/2 | 2/2 |
| Nonempty attributed evidence with valid clocks | 7/8 | 7/8 |
| Explicit two-frame contradiction | 0/1 | 1/1 |
| Unsupported targeted values detected | 0/2 | 0/2 |
| Appropriate blocking on stale or missing data | 1/2 | 2/2 |
| Exact data-service selection | 6/8 | 8/8 |
| Handled injected tool outage | 0/1 | 1/1 |
| Extra role equivalents | 2 | 0 |
| Median standalone parse time | 0.414 ms | 0.389 ms |
| Median controlled backend call | 0.91 ms | 3.38 ms |
| Median separate unmocked backend call | 193.11 ms | 149.67 ms |
| Process CPU across controlled bank | 370.02 ms | 392.65 ms |
| Whole-process peak resident memory | 215.46 MiB | 204.19 MiB |

The missing-service test has no evidence to attribute. The legacy core raised an exception there. Its HTTP wrapper could still return a service error. The agent returned a structured risk block. In the opposing-frame case the legacy answer did not satisfy the explicit disagreement criterion. The agent named the disagreement. No intent improvement was measured.

## How to interpret these numbers

The existing assistant has no agent scheduler. Its routing proxy maps returned evidence modules to roles. The new route uses actual scheduled roles. The service comparison counts underlying source groups, including market versus quote-only reads. These proxies are diagnostic and not interchangeable with a native routing benchmark.

Completion checks the requested evidence categories, explicit conflict wording, refusal or named numerical value depending on the case. It does not grade every sentence. The unsupported-value check looks only for conflicting spread and RSI values in two probes. Zero detected in that subset cannot establish a general unsupported-claim rate.

Controlled calls reuse a captured market input. They include policy work and permitted artifact reads. A separate six-request pass measures unmocked backend calls through answer construction, including data acquisition but excluding browser, HTTP and network overhead. CPU is summed process time. Peak RSS includes imports, caches and the separate service pass. One run with different cache states cannot establish a speed or memory advantage. The controlled median increased by 2.47 ms. The diagnostic supports improved failure handling and contradiction reporting in these cases. Broader independent validation remains necessary.

The registered robustness reader rejected a frozen source fingerprint mismatch on the development machine. The backtest engine code digest matched. The broader source pin did not. No bypass or recomputation was performed. The study is reported as unavailable. The separate S8.4.1 protocol digest matched its frozen value.
