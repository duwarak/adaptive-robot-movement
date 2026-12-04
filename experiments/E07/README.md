# E07 · Unmodeled viscous friction

Can classical feedback outperform adaptive compensation under friction? The extra torque opposes velocity. If ordinary PD tracks better than compensation, gain inversion is a poor universal response to model mismatch.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.28693 |
| adaptive | 0.13740 |
| pd | 0.07313 |

[![Recorded movement](../../media/lab/V12/frame.png)](../../media/lab/V12/movement.mp4)

```bash
python -m adaptive_robot run E07 --seed 101 --controller fixed adaptive pd
python -m adaptive_robot visualize E07 --seed 101 --controller fixed adaptive pd --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/viscous.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/viscous/diagnostics.png) · [Plot source](../../evidence/figures/viscous/source.json)
