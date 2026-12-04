# E00 · Validate the mechanical model

Sixty-five elbow angles cover the full rotation. The independent mass matrix must agree with the MuJoCo matrix and stay positive definite throughout.

[![Recorded movement](../../media/lab/V01/frame.png)](../../media/lab/V01/movement.mp4)

```bash
python -m adaptive_robot run E00 --out runs/E00-repeat
```

[Measured results](../../evidence/special/E00/mass.csv) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
