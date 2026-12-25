# Local drift checks

Each expanding fold compares its eligible outer validation features with that fold's frozen history, fingerprinted in the registry. The most recent eligible development window is December 14–16. No use of the reserved partition or prospective outcomes. The current prospective capture is too small for a new distribution comparison. The monitor never retrains.

For numeric features compare missing proportions separately. Require at least 50 finite values on each side. Use training decile boundaries with duplicate edges removed and 0.5 added to each bin count. PSI = Σ(q−p) ln(q/p), where p is reference and q is recent. KS is the maximum absolute difference between empirical CDFs. Wasserstein is the integral of that difference in feature units. Count violations outside training minima and maxima. A shift of every value by +2 gives Wasserstein 2. For regime categories use recent minus training share. Prediction drift compares original first and last validation blocks per class, so changes can reflect model refitting too.

Latest fold PSI reached 1.912 for ATR, 1.751 for displacement and 1.583 for return dispersion. These deserve monitoring. Extra E neutral probability PSI was 2.190 while Wasserstein was only 0.00673. Tight distributions can produce large relative bin changes from small absolute shifts.

No row-level significance tests are used. The supplementary screen compares differences between sequence means with equal sequence weight. Require 10 available observations per sequence and at least three sequences on each side. Enumerate intact sequence assignments of the same size and apply Holm correction across all 66 supported feature/window contrasts. The smallest adjusted value was 0.647. Exchangeability between sessions remains questionable. A small number of sequences limits power. The screening result cannot exclude changes in variance, tails or missingness. Report key 45aac246ac26f08bc01ca57cb36eb2e05d7a7efbb8c1628861d4a38062df1d91 is stored under data/ml/research83.

**Viva — What is concept drift?** Change in the conditional outcome distribution given inputs. A change in input or forecast distribution alone does not establish it.

**Interview — How should a drift alert be handled?** Check timing, feed quality, session coverage, missingness and observed delayed outcome loss separately. Require review before any change to the model.
