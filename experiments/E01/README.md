# E01 · Healthy tracking

Does the frozen student follow healthy motion? A trained policy should follow the nominal target with small joint error. Any benefit from compensation here suggests a biased nominal fit.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.03415 |
| adaptive | 0.03415 |
| teacher | 0.00152 |

[![Recorded movement](../../media/lab/V02/frame.png)](../../media/lab/V02/movement.mp4)

```bash
python -m adaptive_robot run E01 --seed 101 --controller fixed adaptive teacher
python -m adaptive_robot visualize E01 --seed 101 --controller fixed adaptive teacher --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/nominal.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/nominal/diagnostics.png) · [Plot source](../../evidence/figures/nominal/source.json)
