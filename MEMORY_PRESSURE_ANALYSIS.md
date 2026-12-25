# M1 memory observations · 25 December

scripts.resources16 captured macOS process RSS by command substring and host counters before, between and after the two measurements. RSS in KiB can double count shared pages. Worker matching is approximate. Swap and compression are system-wide. No per-process swap attribution is available.

|Measure|Start|15 minutes|75 minutes|
|---|---:|---:|---:|
|System swap used MiB|8732.38|8793.31|8112.75|
|memory_pressure free %|34|31|34|
|Compressor occupied 16 KiB pages|206311|228248|222623|
|Cumulative swapins|91189534|91375223|91578359|
|Cumulative swapouts|93660122|93849374|94029022|
|Web|12816|23496|23360|
|Script workers|88472|108412|108772|
|Ingestion|14132|13848|14340|
|Legacy API / Vite|6848 / 8384|9192 / 10176|8088 / 9984|
|Chrome|186152|360756|375580|
|Docker host processes|78464|75920|78256|
|MT5 / Wine|12872 / 1996|10440 / 2532|9940 / 2724|

PostgreSQL container spot measurement after sampling was 251 MiB and 0.30% CPU. Container memory may overlap host accounting. Web median/peak RSS was 26.51/132.16 MiB over 15 minutes and 26.35/27.98 over the hour. Median/peak CPU 1.3/8.0% and 0.9/8.6%. Phase 15 hour measured 19.93/84.70 MiB and 0.8/6.2%. Different feed workloads preclude a causal comparison. Host swap dropped 619.63 MiB but paging continued and median web RSS rose. No demonstrated general memory reduction.

Stream cache holds 16 second/frame snapshots, recent history 180 bars, browser receipt history 180 entries, assistant source caches 4/1/1 and retrieval at most 12 indexes. No additional financial models loaded. Native Chrome avoids the observed translated startup issue. The worker can execute separately but scripts.start couples its lifetime to 8000 and 5173. Defer migration until authorized downtime using the one-owner transition and rollback in RESOURCE_OPTIMIZATION.md.
