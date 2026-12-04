# E03 · Half shoulder torque

Can online gain estimation restore tracking after 50% shoulder weakening? Inverse scaling should reduce joint error while the command has headroom. Compare the same policy and starts with scaling enabled and disabled.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.10574 |
| adaptive | 0.03767 |
| gated | 0.05248 |
| pd | 0.08315 |
| oracle | 0.03415 |

[![Recorded movement](../../media/lab/V16/frame.png)](../../media/lab/V16/movement.mp4)

```bash
python -m adaptive_robot run E03 --seed 101 --controller fixed adaptive gated pd oracle
python -m adaptive_robot visualize E03 --seed 101 --controller fixed adaptive gated pd oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/loss50.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/loss50/diagnostics.png) · [Plot source](../../evidence/figures/loss50/source.json)
