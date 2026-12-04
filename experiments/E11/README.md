# E11 · Compound disturbances

What happens when loss, friction and delay coincide? Simultaneous weakening, delay and damping violate more than one estimator assumption. Compare all controllers on exactly the same composite plant.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.26010 |
| adaptive | 0.10984 |
| gated | 0.25591 |
| pd | 0.09197 |
| oracle | 0.23547 |

```bash
python -m adaptive_robot run E11 --seed 101 --controller fixed adaptive gated pd oracle
python -m adaptive_robot visualize E11 --seed 101 --controller fixed adaptive gated pd oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/compound.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/compound/diagnostics.png) · [Plot source](../../evidence/figures/compound/source.json)
