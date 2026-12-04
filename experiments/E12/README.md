# E12 · Estimate without compensation

Does estimation change motion when compensation is disabled? With correction disabled, storing a gain estimate should leave both issued torque and motion identical to the fixed policy.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.10574 |
| estimate_only | 0.10574 |
| adaptive | 0.03767 |

[![Recorded movement](../../media/lab/V08/frame.png)](../../media/lab/V08/movement.mp4)

```bash
python -m adaptive_robot run E12 --seed 101 --controller fixed estimate_only adaptive
python -m adaptive_robot visualize E12 --seed 101 --controller fixed estimate_only adaptive --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/loss50.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/loss50/diagnostics.png) · [Plot source](../../evidence/figures/loss50/source.json)
