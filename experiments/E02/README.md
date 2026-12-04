# E02 · Imitation versus its teacher

How closely does the student track compared with its teacher? A student trained on teacher torque labels should approach the teacher in closed loop. The held-out torque loss alone cannot establish that.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.03415 |
| teacher | 0.00152 |
| pd | 0.04508 |

[![Recorded movement](../../media/lab/V03/frame.png)](../../media/lab/V03/movement.mp4)

```bash
python -m adaptive_robot run E02 --seed 101 --controller fixed teacher pd
python -m adaptive_robot visualize E02 --seed 101 --controller fixed teacher pd --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/nominal.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/nominal/diagnostics.png) · [Plot source](../../evidence/figures/nominal/source.json)
