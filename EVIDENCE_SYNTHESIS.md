# Evidence synthesis

The family function in backend/app/workspace.py projects the selected snapshot into five groups.

| Group | Input |
|---|---|
| Structure | Selected frame direction |
| Trend | Single technical classification, including strong variants |
| Momentum | Sign of MACD histogram |
| Pattern | Direction only after confirmation |
| Last sweep | Side of the latest available sweep mark |

Positive and negative groups are listed separately. Zero has no direction and missing observations remain unknown. Late frames and unsupported feed states suppress directional groups and eligibility. Several moving averages can inform the trend classification only once. The groups can still be correlated.

Strength, volatility, levels within 0.25 ATR, rule eligibility and frame alignment add context. They are never summed into a confidence score. Both sides of 15 rules share the snapshot. Only current strict views on the configured reference broker can attach the pinned R10.1 study. Preserve negative estimates, sample counts, costs and uncertainty when interpreting it.
