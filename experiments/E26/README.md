# E26 · Cross reference speed and available torque

The 2 × 3 factorial separates speed from gain across six controllers and three seeds. Under 10% authority at 1.7× speed, tuned PID scored 0.74450 rad, adaptive control 4.82032 rad and the oracle 4.63743 rad. Conditional integration suppressed windup. These gains were selected on independent tuning seeds.

[![Recorded movement](../../media/lab/V15/frame.png)](../../media/lab/V15/movement.mp4)

```bash
python -m adaptive_robot.studies --out runs/mechanics-repeat
```

[Measured results](../../evidence/analysis/factorial_means.csv) · [Extension protocol](../../docs/extension-protocol.md) · [Implementation](../../adaptive_robot/studies.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)

![Training, sensing, factorial and actuator findings](../../evidence/analysis/findings.png)
