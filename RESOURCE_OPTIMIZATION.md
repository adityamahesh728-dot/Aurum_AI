# Local resources · 8 GB M1

Before deployment swap used 9,292.81 MiB of 10,240. PostgreSQL container 245.9 MiB of 3.825 GiB and 1.08% CPU at spot check. Sampled process RSS includes shared pages and excludes swapped-out pages. Comparisons are observational, with different workloads and process ages.

|Hour|Component|Samples|Median / peak RSS MiB|Median / peak CPU %|
|---|---|---|---|---|
|22b18|backend.app.ops.web|391|19.38 / 65.90|1.00 / 40.90|
|22b18|scripts.forward81|354|4.86 / 15.05|0.00 / 3.00|
|22b18|scripts.observe82|354|2.73 / 7.34|0.00 / 2.30|
|22b18|scripts.shadow84|354|14.01 / 24.93|0.00 / 21.80|
|22b18|scripts.review84|354|3.86 / 29.09|0.00 / 24.10|
|22b18|backend.app.worker|354|13.30 / 16.75|0.90 / 8.40|
|22b18|uvicorn backend.app.main|354|22.61 / 161.75|1.95 / 85.50|
|22b18|frontend/node_modules/.bin/vite|354|10.39 / 20.97|0.00 / 3.30|
|22b18|scripts.ops12|356|10.04 / 43.79|0.65 / 68.10|
|952e05|backend.app.ops.web|360|19.93 / 84.70|0.80 / 6.20|
|952e05|scripts.forward81|360|11.48 / 19.00|0.00 / 5.70|
|952e05|scripts.observe82|360|5.15 / 10.52|0.00 / 1.70|
|952e05|scripts.shadow84|360|14.21 / 45.18|0.00 / 7.20|
|952e05|scripts.review84|360|3.64 / 17.63|0.00 / 0.00|
|952e05|backend.app.worker|360|13.44 / 17.34|0.90 / 9.50|
|952e05|uvicorn backend.app.main|360|7.71 / 89.24|0.30 / 47.30|
|952e05|frontend/node_modules/.bin/vite|360|9.27 / 19.81|0.00 / 2.20|
|952e05|scripts.ops12|360|9.98 / 10.80|0.90 / 8.10|

22b18 precedes deployment. 952e05 follows it. Avoid duplicate M1 reads, reuse per-second snapshots and refresh recent bars on candle changes and reconnection. No new model loads or pool sizing changes. No proof of leak freedom or causal memory savings. Keep optional inference disabled.

Legacy scripts.start owns ingestion alongside 8000 and 5173. Its sibling shutdown semantics couple their lifetimes. Leave them running. In a future authorized collection outage only, record worker positions and PIDs, stop the known parent normally, launch a single supervised ingestion worker, verify fresh closes and duplicate protection. If unavailable stop that worker and restore the original parent. Never run both ingesters together.

Near hour end swap used 8,783 MiB of 10,240. PostgreSQL 240.9 MiB of 3.825 GiB and 0.81% CPU. Substantial swap remains.
