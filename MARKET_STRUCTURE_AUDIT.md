# Market structure chronology

The new synthetic test compares the first 65 closes against events available by second 3900 in a 110-bar run. The append path and a cold structure recomputation return identical event histories for that series. Independent checks verify HH, HL, LH, LL, EQH and EQL with a symmetric tolerance. A plateau confirms the first equal high only after two right bars. No event can be inferred at the pivot origin from this test.

The engine separates internal and external confirmed pivots. Structure.advance consumes current displacement and earlier breaks. Review BOS, CHoCH and MSS as state transitions. Areas are updated separately by displacement, gap, block, liquidity and sweep rules. FVG geometry uses three candles. Premium and discount require a nonzero dealing range. Review backend/tests/test_structure.py for specific branch fixtures and backend/app/structure/engine.py for the chronological loop.

A sweep, displacement, candidate block, FVG and trend change can all depend on the same impulse. They are correlated observations. Neither executed stop orders nor institutional intent is identifiable here. The synthetic trace cannot guarantee each rare branch appeared. Shared pivot and pattern dependencies limit independence even after a structure cache reset. No accuracy or economic value inferred.
