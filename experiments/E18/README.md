# E18 · Physical recovery limits

Does compensation fail near the torque ceiling? At 1.7× speed and 10% authority the shoulder can deliver only 0.65 N m. Even perfect gain information cannot recover an infeasible command.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 5.16513 |
| adaptive | 4.72495 |
| gated | 5.16505 |
| pd | 1.18247 |
| oracle | 4.57243 |

[![Recorded movement](../../media/lab/V15/frame.png)](../../media/lab/V15/movement.mp4)

```bash
python -m adaptive_robot run E18 --seed 101 --controller fixed adaptive gated pd oracle
python -m adaptive_robot visualize E18 --seed 101 --controller fixed adaptive gated pd oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/severe.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/severe/diagnostics.png) · [Plot source](../../evidence/figures/severe/source.json)
