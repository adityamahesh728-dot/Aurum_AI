# Local performance · 23 December 2026

Apple M1, 8 GiB. Four independent Vite/API preview pairs were retired after verifying the canonical build. Loopback application listeners fell from ten to three including two retained under the old ingest supervisor. Its parent can terminate the ingestion worker when a sibling exits, so leave ports 8000 and 5173 alone for this session. Future starts use only 8120.

A post-consolidation ps sample showed CPU and resident MiB respectively.

|Process|CPU %|RSS MiB|
|---|---:|---:|
|Canonical API and static assets|0.1|9.9|
|Guardian|4.0|11.1|
|Ingestion|0.5|13.6|
|Collector|0|3.5|
|Observer|0|3.9|
|Issuer|0|16.9|
|Review|0|6.5|
|Legacy API|2.7|21.7|
|Legacy Vite|0.1|10.1|

Docker stats showed PostgreSQL 4.20% CPU and 241.9 MiB against a 3.825 GiB container limit. The database occupied about 177 MB with 16 connections in a later sample. Free disk was 35.66 GB. memory_pressure reported 29% system-wide free. RSS excludes compressed pages. Browser renderer and Docker VM overhead were not isolated. Avoid new inference workloads with Docker and Wine active. No model installation or inference benchmark.

The production assistant answered a resistance request in 1.615 s, robustness responded in 366 ms and forward health in 122 ms. The Vite entry was 506.40 kB minified and 160.52 kB gzip. Serve the built assets without a Vite process. Cached operations reports avoid repeated analytical work across tabs. The first and second soak peak API times were 161.06 and 66.76 ms under different loads. These short windows cannot establish a speedup or rule out memory growth. Original forward observer logs and dataset scans grow with time. Monitor them before extending retention. Avoid large offline studies near quarter-hour closes.
