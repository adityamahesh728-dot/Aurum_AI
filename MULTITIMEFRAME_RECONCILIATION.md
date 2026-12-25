# AurumReference 1797863788 · M1 reconstruction

- M1 {'native': 27171, 'first_wall': '2026.11.23 01:00:00', 'last_wall': '2026.12.21 16:35:00', 'complete': 27171, 'exact': 27171, 'short': 0}
- M5 {'native': 5434, 'first_wall': '2026.11.23 01:00:00', 'last_wall': '2026.12.21 16:30:00', 'complete': 5434, 'exact': 5434, 'short': 0}
- M15 {'native': 1811, 'first_wall': '2026.11.23 01:00:00', 'last_wall': '2026.12.21 16:15:00', 'complete': 1811, 'exact': 1811, 'short': 0}
- H1 {'native': 453, 'first_wall': '2026.11.23 01:00:00', 'last_wall': '2026.12.21 15:00:00', 'complete': 451, 'exact': 451, 'short': 0, 'partial': 2}
- H4 {'native': 124, 'first_wall': '2026.11.23 00:00:00', 'last_wall': '2026.12.21 12:00:00', 'partial': 23, 'complete': 101, 'exact': 101, 'short': 18}
- D1 {'native': 20, 'first_wall': '2026.11.23 00:00:00', 'last_wall': '2026.12.18 00:00:00', 'partial': 20}

Native captures are separate, strictly ordered unique opens. Compare aligned buckets only when all scheduled M1 minutes exist. Exact includes OHLC, tick and real volume, and minimum spread for M5 through H4. Short counts truncated session buckets. No full D1 was compared. Native exports supply opens and a closed flag, not explicit closing instants. Therefore final boundaries, DST and holiday exceptions cannot be independently certified. Keep H1 and H4 limited to eligible buckets and D1 blocked. No replacements.
