# E24 · Teacher-state cloning and DAgger

Six models received equal sample and update budgets. On half-torque tests mean error was 0.10553 rad for cloning and 0.10468 for DAgger. On faster motion it was 1.25179 and 1.25418 rad. The small, mixed differences do not establish a general DAgger advantage.

```bash
python -m adaptive_robot train --method behavioral-cloning --seed 11 --out runs/bc-11
python -m adaptive_robot train --method dagger --seed 11 --out runs/dagger-11
```

[Measured results](../../evidence/analysis/learning.csv) · [Extension protocol](../../docs/extension-protocol.md) · [Implementation](../../adaptive_robot/learning.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)

![Training, sensing, factorial and actuator findings](../../evidence/analysis/findings.png)
