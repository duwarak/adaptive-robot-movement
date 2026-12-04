# E23 · Falsify unique motor diagnosis

A weak motor delivering half of the command and a healthy motor opposed by half the command have equal net torque. Maximum angle difference was exactly zero in seed 101, despite a motor torque difference reaching 1.0494 N m.

[![Recorded movement](../../media/lab/V11/frame.png)](../../media/lab/V11/movement.mp4)

```bash
python -m adaptive_robot run E23 --out runs/E23-repeat
```

[Measured results](../../evidence/special/E23/equivalence.json) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
