# E14 · Oracle comparison

How close is adaptive tracking to the gain-informed oracle? The oracle knows the actual motor gain and shares the same command limit. A gap to the oracle measures the cost of estimation on this test.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.10574 |
| adaptive | 0.03767 |
| oracle | 0.03415 |

[![Recorded movement](../../media/lab/V07/frame.png)](../../media/lab/V07/movement.mp4)

```bash
python -m adaptive_robot run E14 --seed 101 --controller fixed adaptive oracle
python -m adaptive_robot visualize E14 --seed 101 --controller fixed adaptive oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/loss50.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/loss50/diagnostics.png) · [Plot source](../../evidence/figures/loss50/source.json)
