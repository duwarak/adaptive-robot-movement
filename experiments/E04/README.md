# E04 · Changing loss severity

How does lower shoulder authority affect compensation? A smaller remaining gain requires a larger command for the same delivered torque. At the common limit, perfect inversion becomes impossible.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.23467 |
| adaptive | 0.04179 |
| oracle | 0.03415 |

[![Recorded movement](../../media/lab/V09/frame.png)](../../media/lab/V09/movement.mp4)

```bash
python -m adaptive_robot run E04 --seed 101 --controller fixed adaptive oracle
python -m adaptive_robot visualize E04 --seed 101 --controller fixed adaptive oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/loss70.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/loss70/diagnostics.png) · [Plot source](../../evidence/figures/loss70/source.json)
