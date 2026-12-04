# E05 · Gradual weakening

Can adaptation track a gradual loss of authority? A moving-window estimate should lag a gain that changes during its observation window. A ramp lasting 1.2 s tests that delay.

The table gives post-event joint-angle RMSE, averaged across paired seeds 101, 102 and 103. Smaller values indicate closer tracking. The arm uses a 5 ms simulation step and a ±6.5 N m command limit.

| Controller | RMSE (rad) |
| --- | ---: |
| fixed | 0.07810 |
| adaptive | 0.03405 |
| oracle | 0.03415 |

```bash
python -m adaptive_robot run E05 --seed 101 --controller fixed adaptive oracle
python -m adaptive_robot visualize E05 --seed 101 --controller fixed adaptive oracle --show
```

[Condition and command budget](../../configs/locked-v1.json) · [Plant and scoring implementation](../../src/challenge.py) · [Raw states and commands](../../results_locked/trials/gradual.npz) · [Statistics and recovery](../../results_locked/review/summary.csv) · [Mechanics, equations and identifiability](../../docs/science.md) · [Study index](../README.md)

[Seed 101 joint, torque, gain and residual plots](../../evidence/figures/gradual/diagnostics.png) · [Plot source](../../evidence/figures/gradual/source.json)
