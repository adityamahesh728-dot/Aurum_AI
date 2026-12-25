# Local inference readiness · Apple M1, 8 GB

**Blocked for concurrent operation.** During the initial check macOS reported 10,047.31 MB swap in use out of 11,264 MB allocated, memory_pressure -Q reported 32% system-wide free, and available disk was 34.9 GB. These host-wide readings include other applications and previously swapped pages. They do not establish which process caused pressure. During the interrupted Phase 13 run, 326 usable process snapshots showed summed tracked resident memory median 120.03 MB and max 263.91 MB, and summed CPU median 6.4% and max 92%. This excludes Docker VM, all untracked processes and compressed or swapped pages. Missing samples and sleep can materially bias these numbers.

The 54 issued observations in the operational snapshot had median latency 5.37 seconds, p95 58.76 and max 114.69 within a fixed 120-second window. Conditioning on success hides misses. Preserve capacity for ingestion and issuance before adding inference.

For planning only, four bits per parameter imply minimum weight storage of roughly 0.5 GB for 1B parameters, 1.5 GB for 3B or 3.5 GB for 7B, before quantization metadata, runtime, cache, context and other apps. Even a 1B experiment would require a separate approved offline trial with bounded context, one request at a time, memory/CPU limits, monitoring for swap growth and deadline misses, and a kill switch. Do not run it alongside prospective collection on these measurements.

Keep deterministic local tools authoritative. On timeout, missing evidence, resource contention or invalid citations return the existing deterministic answer. No model, inference service or weight download was added.

During browser tracing a second reading rose to 12,403.38 MB swap usage with 29% reported free. The initial trace process timed out after 135 seconds. The increase reinforces the need for isolation. Attribution to a specific process is unverified.
