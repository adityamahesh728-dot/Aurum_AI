# MetaQuotes-Demo acquisition · H17

On this Mac the exporter directory is ~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/MQL5/Files/Aurum. Use the terminal's own data folder if it differs.

The December 22 availability_1797916411.tsv records a 1,000,000 bar cap, server first date 2004-06-11, terminal first 2025-06-11 00:00 and M1 series first 2025-06-11 01:00 with 531,030 bars. These are dated metadata. The 2004 date does not establish accessible M1 history. No corresponding maximum for M5, M15, H1, H4 or D1 was exported. See MULTITIMEFRAME_RECONCILIATION.md for actual native windows. Only December 2026 XAUUSD tick-cache filename metadata was found. Tick retention and historical depth are unknown.

## Mac runbook

1. Keep the existing demo connection, XAUUSD symbol, AurumExport23 and disabled algorithmic trading. No passwords or new software are required. In MT5 choose File → Open Data Folder. Open MQL5 then Scripts.
2. In Finder press Command Shift G and enter ~/Aurum_AI/mt5. Copy AurumHistory17.mq5 into that Scripts folder. Preserve the original exporter. Use a separate XAUUSD chart.
3. Open MetaEditor via Tools → MetaQuotes Language Editor. Open the new script and click Compile. If there are errors stop and retain the compiler output. Return to MT5, open View → Navigator, right-click Scripts and Refresh.
4. Drag AurumHistory17 onto the chart. Leave AvailabilityOnly true. Optionally enable ProbeTicks for up to 32 recent ticks, count only. Click OK. Inspect Experts and the new MQL5/Files/Aurum/history17/manifest_*.tsv. Series dates are broker wall seconds from the 1970 epoch. A zero is unknown. Load older history with Auto Scroll off and Home (Fn Left Arrow), then repeat. Do not restart MT5 during sampling.
5. For the first real batch set AvailabilityOnly false, Frame M1, FromServer 2025.06.11 01:00 and UntilServer 2025.12.22 07:13, using a later start if the new series boundary requires it. Both times are broker-local. Leave MaxBatches 12 and PauseMs 1000. Run again with identical settings to resume. Published weekly files are checkpoints. Check the manifest after each invocation. A partial week before the loaded boundary stops with unconfirmed coverage. Retry after synchronization or narrow the start.
6. If earlier history becomes available extend FromServer toward 2021.12.25 00:00. The cap can prevent five M1 years. Do not change global settings or infer unavailable bars. For M5, M15, H1, H4 and D1 select one at a time with aligned midnight boundaries. Start with 2021.12.25 through exclusive 2026.07.01, then separately 2026.09.10 through 2026.12.22, subject to available series. Never export across July 1–September 10 protection. To collect matching M1 for an earlier higher-frame batch choose the identical unprotected interval.
7. From Terminal run the following from the project root. First inspect the dry run. The second invocation is optional and writes only a private local SQLite staging ledger.

       cd ~/Aurum_AI
       .venv/bin/python -m scripts.stage17 --limit 12
       .venv/bin/python -m scripts.stage17 --limit 12 --stage

8. Repeat until no new files remain. Do not rename incomplete files. Preserve the manifest alongside exports. The script skips old published files and never replaces them. For a conflict preserve both sources separately and investigate before continuing. No exporter has been installed or compiled by this run.

This phase found no new H17 batches. The original AurumHistory combines M1 acquisition with study capture and defaults to one year. H17 separates timeframe selection, metadata, explicit unconfirmed stops and a separate output directory. It records the active open separately and excludes incomplete bars from ingestion. No tick prices or account details are stored by the probe.
