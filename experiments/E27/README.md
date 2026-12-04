# E27 · Distinguish gain loss from a force ceiling

With the same PD law and nominal speed, halving native gain produced 0.08361 rad error while a half-force ceiling produced 0.04536 rad. A hard ceiling acts only above a demand threshold. At higher speed, lag plus a speed-dependent torque envelope increased error relative to the ceiling alone.

```bash
python -m adaptive_robot.studies --out runs/mechanics-repeat
```

[Measured results](../../evidence/analysis/actuator_means.csv) · [Extension protocol](../../docs/extension-protocol.md) · [Implementation](../../adaptive_robot/studies.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)

![Training, sensing, factorial and actuator findings](../../evidence/analysis/findings.png)
