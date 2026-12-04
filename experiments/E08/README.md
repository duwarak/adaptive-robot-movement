# E08 · Noisy state measurements

How sensitive is compensation to noisy observed velocity? Noise in successive velocity measurements enters a finite difference divided by 5 ms. An unfiltered inverse-dynamics residual can amplify that noise.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.10573 |
| adaptive | 0.03855 |
| gated | 0.09709 |

```bash
python -m adaptive_robot run E08 --seed 101 --controller fixed adaptive gated
python -m adaptive_robot visualize E08 --seed 101 --controller fixed adaptive gated --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/noise.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/noise/diagnostics.png) · [Plot source](../../evidence/figures/noise/source.json)
