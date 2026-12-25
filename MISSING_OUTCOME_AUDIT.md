# Terminal missing outcomes · S8.4.1

UTC origin and due. Steps 1–4 close at +15/+30/+45/+60 minutes. Missing at decision uses current ingestion timestamps as a proxy, not a reconstruction of earlier DB state. No scores or predictions read.

|Origin|Due|Recorded|Missing steps then|Missing now|Available closes now UTC|Session template at due|
|---|---|---|---|---|---|---|
|2026-12-23 08:00|2026-12-23 09:00|2026-12-23 09:02|[4]|[]|['2026-12-23 08:15', '2026-12-23 08:30', '2026-12-23 08:45', '2026-12-23 09:00']|inside|
|2026-12-24 12:30|2026-12-24 13:30|2026-12-24 16:54|[4]|[]|['2026-12-24 12:45', '2026-12-24 13:00', '2026-12-24 13:15', '2026-12-24 13:30']|inside|
|2026-12-24 12:45|2026-12-24 13:45|2026-12-24 16:54|[3, 4]|[]|['2026-12-24 13:00', '2026-12-24 13:15', '2026-12-24 13:30', '2026-12-24 13:45']|inside|
|2026-12-24 13:00|2026-12-24 14:00|2026-12-24 16:54|[2, 3, 4]|[]|['2026-12-24 13:15', '2026-12-24 13:30', '2026-12-24 13:45', '2026-12-24 14:00']|inside|
|2026-12-24 13:15|2026-12-24 14:15|2026-12-24 16:54|[1, 2, 3, 4]|[]|['2026-12-24 13:30', '2026-12-24 13:45', '2026-12-24 14:00', '2026-12-24 14:15']|inside|
|2026-12-24 17:30|2026-12-24 18:30|2026-12-25 11:39|[4]|[]|['2026-12-24 17:45', '2026-12-24 18:00', '2026-12-24 18:15', '2026-12-24 18:30']|inside|
|2026-12-24 17:45|2026-12-24 18:45|2026-12-25 11:39|[3, 4]|[]|['2026-12-24 18:00', '2026-12-24 18:15', '2026-12-24 18:30', '2026-12-24 18:45']|inside|
|2026-12-24 18:00|2026-12-24 19:00|2026-12-25 11:39|[2, 3, 4]|[4]|['2026-12-24 18:15', '2026-12-24 18:30', '2026-12-24 18:45']|inside|
|2026-12-24 18:15|2026-12-24 19:15|2026-12-25 11:39|[1, 2, 3, 4]|[3, 4]|['2026-12-24 18:30', '2026-12-24 18:45']|inside|

All nine remain MISSING. Seven horizons now have complete history. No revision permitted. Four due times cluster at 13:30–14:15 and four at 18:30–19:15 UTC on December 24. The shared delayed recording times and ingestion gaps indicate interruptions inside the working template. No evidence establishes a broker holiday or verified close as cause. The last two lack the 19:00 and/or 19:15 closes. The resolver requires four consecutive M15 bars, allows 120 seconds after due for missing data, and skips any existing result.
