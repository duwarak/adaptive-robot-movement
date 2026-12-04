# E22 · Test estimator sensitivity

On a clean, fixed-command seed-101 trace, a 20-step window yielded 0.00295 gain MAE and a 120-step window yielded 0.01243. These offline fits do not measure closed-loop noise robustness.

```bash
python -m adaptive_robot run E22 --out runs/E22-repeat
```

[Measured results](../../evidence/special/E22/sensitivity.csv) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
