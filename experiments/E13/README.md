# E13 · Classical feedback under load

How do PD, the teacher and learned compensation compare under load? A PD controller needs no learned torque map. Viscous friction tests whether feedback alone can outperform online gain compensation.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| pd | 0.07313 |
| teacher | 0.27974 |
| adaptive | 0.13740 |

[![Recorded movement](../../media/lab/V14/frame.png)](../../media/lab/V14/movement.mp4)

```bash
python -m adaptive_robot run E13 --seed 101 --controller pd teacher adaptive
python -m adaptive_robot visualize E13 --seed 101 --controller pd teacher adaptive --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/viscous.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/viscous/diagnostics.png) · [Plot source](../../evidence/figures/viscous/source.json)
