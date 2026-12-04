# E19 · Residual-gated compensation

Does a small-residual gate improve noisy tracking? A gate can reject a gain estimate when the regression fits poorly. It can also withhold useful compensation, so both joint error and gate occupancy matter.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.10573 |
| adaptive | 0.03855 |
| gated | 0.09709 |

[![Recorded movement](../../media/lab/V13/frame.png)](../../media/lab/V13/movement.mp4)

```bash
python -m adaptive_robot run E19 --seed 101 --controller fixed adaptive gated
python -m adaptive_robot visualize E19 --seed 101 --controller fixed adaptive gated --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/noise.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/noise/diagnostics.png) · [Plot source](../../evidence/figures/noise/source.json)
