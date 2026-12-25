# BT10.1 exit definitions

Let P be executable opening fill, s the direction and A the initialized signal ATR. Risk U is the positive signed distance from fill to the initial rounded stop. The stop rounds outward and the target away from entry. All methods use an eight-bar cap by default, counting entry as the first bar. Remaining positions close at the cap's closing quote. Invalid or missing boundaries exclude the simulation.

| Exit | Initial stop | Objective |
|---|---|---|
| A | Frozen S9 invalidation | P + 2sU |
| B | P − sA | P + 2sA |
| C | Frozen S9 invalidation | P × (1 + 0.01s) |
| D | Frozen S9 invalidation | Nearest opposing edge recorded at confirmation |
| E | P − sA | No fixed target. Tighten to close − s × updated ATR after each completed close |

D never looks ahead for a better level. E never loosens a stop. The update first applies to the next candle. Missing future bars cannot imply a timeout or win.

At P=100, structural stop 98 and ATR 1, a bullish A targets 104, B targets 102 with stop 99, C targets 101, and D requires a known opposing edge. E moves the initial 99 to 100 after a close of 101 with unchanged ATR. A bearish C targets 99. A 1% change in underlying price implies no particular account return.

**Viva — Why use entry-based targets?** A gap changes the distance to invalidation and hence the risk actually modeled.
