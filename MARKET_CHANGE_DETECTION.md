# Market change detection

GET /api/workspace/changes accepts frame, mode, until (UTC epoch seconds) and window (bar, 15, 60 or 240). The bar comparison starts one second before the latest eligible close and requires the previous close to have been available then. Minute windows subtract elapsed clock time. Unavailable baselines return 422.

Each cutoff constrains both close and ingestion time. Protected history stays excluded. Compare the two endpoints and inspect timestamped marks and available strategy observations separately. An endpoint difference alone does not establish the exact crossing time. Repeated toggles can disappear between endpoints. The M1 spread summary is a bar proxy for spread, with no tick reconstruction.

The event scan is bounded to 500 recent marks across frames and the strategy ledger context to four observations. Treat partial results as incomplete even when the request succeeds. All four windows returned HTTP 200 in the documented replay. Absence of a listed change does not establish stability.
