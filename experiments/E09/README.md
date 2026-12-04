# E09 · Command delay

What does a 20 ms command delay do to tracking? A 20 ms delay separates the issued command from the torque that caused the current acceleration. An instantaneous gain model assigns the discrepancy to the wrong time.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.03618 |
| adaptive | 0.03400 |
| gated | 0.03351 |

```bash
python -m adaptive_robot run E09 --seed 101 --controller fixed adaptive gated
python -m adaptive_robot visualize E09 --seed 101 --controller fixed adaptive gated --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/delay.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/delay/diagnostics.png) · [Plot source](../../evidence/figures/delay/source.json)
