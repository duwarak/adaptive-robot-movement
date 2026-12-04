# E06 · External torque pulse

Does a short external torque cause a false motor diagnosis? An external shoulder impulse lasts 0.4 s. A low estimated gain during this pulse would be a false diagnosis because the motor stays healthy.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.05049 |
| adaptive | 0.03540 |
| gated | 0.04107 |

[![Recorded movement](../../media/lab/V10/frame.png)](../../media/lab/V10/movement.mp4)

```bash
python -m adaptive_robot run E06 --seed 101 --controller fixed adaptive gated
python -m adaptive_robot visualize E06 --seed 101 --controller fixed adaptive gated --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/pulse.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/pulse/diagnostics.png) · [Plot source](../../evidence/figures/pulse/source.json)
