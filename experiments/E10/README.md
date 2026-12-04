# E10 · Higher inertia

Can the estimator confuse extra inertia with weak actuation? Scaling masses and inertias by 1.4 changes the acceleration at full actuator gain. A motion-only regression still assumes the original mass.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.03514 |
| adaptive | 0.03415 |
| teacher | 0.01329 |

```bash
python -m adaptive_robot run E10 --seed 101 --controller fixed adaptive teacher
python -m adaptive_robot visualize E10 --seed 101 --controller fixed adaptive teacher --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/inertia.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/inertia/diagnostics.png) · [Plot source](../../evidence/figures/inertia/source.json)
