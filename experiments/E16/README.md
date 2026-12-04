# E16 · Measure control computation

The CPU control-and-update kernel averaged 69.67 µs and its 95th percentile was 89.61 µs on this run. The 5 ms physics step is a reference budget. The benchmark excludes rendering and stepping.

```bash
python -m adaptive_robot run E16 --out runs/E16-repeat
```

[Measured results](../../evidence/special/E16/timing.json) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
