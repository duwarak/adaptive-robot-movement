# Locked evaluation v1

Frozen before running the new comparison. The original retained model and five evaluation seeds are already development evidence in commit `011d8ca`. Seeds 101–103 are fresh matched evaluation seeds. They vary the trajectory and observation noise and share a single trained policy. Repeated use of these cases provides regression evidence.

All controllers receive the same reference, initial state, observation noise stream, time and torque budget within each seed. Only the oracle reads the injected gain. The main endpoint is post-event, two-joint position RMSE. Report all per-seed scores, physical saturation, endpoint error, command variation, and healthy-motor false alarms. The extra gain-fit gate uses recent command energy and a normalized torque-fit residual below 0.2. This statistic measures agreement with the model. A proportional external torque can fool it exactly.

| Testable claim | Evidence against it |
|---|---|
| The adaptive policy tracks better than fixed with 50% shoulder authority. | Paired RMSE does not drop consistently across fresh seeds. |
| Good fit implies correct diagnosis. | A healthy motor with an opposing torque proportional to its command produces the same state history as the weak motor. |
| Residual gating helps under model mismatch. | It adds error, misses real loss, or continues to report degradation in healthy trials. |
| Compensation restores nominal performance at any severity. | Tracking deteriorates or requests saturate when authority is limited. |

The inertia condition uniformly increases both links' mass and rotational inertia from reset. Faster references apply from reset. Other disturbances start at 2.4 s. Gradual loss takes 1.2 s to reach 50%. The mimic condition applies an external shoulder torque equal to half the issued torque with opposite sign. Where delay is active, the estimator sees its issued command, and the plant receives an older command. Retain all conditions regardless of outcome.
