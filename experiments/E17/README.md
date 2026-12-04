# E17 · A faster reference

How does a faster trajectory change closed-loop performance? Reference velocity scales with speed and acceleration with its square. This condition combines 1.45× speed and half authority. E26 varies the factors independently.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.79971 |
| adaptive | 0.57656 |
| pd | 0.33055 |
| oracle | 0.57555 |

```bash
python -m adaptive_robot run E17 --seed 101 --controller fixed adaptive pd oracle
python -m adaptive_robot visualize E17 --seed 101 --controller fixed adaptive pd oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/unseen.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/unseen/diagnostics.png) · [Plot source](../../evidence/figures/unseen/source.json)
