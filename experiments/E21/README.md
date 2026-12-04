# E21 · Test demonstration coverage

Two retained checkpoints track the same trajectories. On the nominal seed-101 reference, the policy trained with perturbed observations scored 0.03643 rad versus 0.31588 for nominal-only training. This pair shares one training seed.

[![Recorded movement](../../media/lab/V05/frame.png)](../../media/lab/V05/movement.mp4)

```bash
python -m adaptive_robot run E21 --out runs/E21-repeat
```

[Measured results](../../evidence/special/E21/coverage.csv) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
