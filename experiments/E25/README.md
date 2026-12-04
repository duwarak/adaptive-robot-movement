# E25 · Break the ambiguity with a torque observation

Across three seeds, the simulated torque sensor classified all 36 eligible windows of the weak motor as weak and none of the 36 healthy opposing-load windows. Motion-only thresholding flagged both in every window. Simulated independent Gaussian motor-force noise was 0.05 N m.

[![Recorded movement](../../media/lab/V11/frame.png)](../../media/lab/V11/movement.mp4)

```bash
python -m adaptive_robot.studies --out runs/mechanics-repeat
```

[Measured results](../../evidence/analysis/sensors.csv) · [Extension protocol](../../docs/extension-protocol.md) · [Implementation](../../adaptive_robot/studies.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)

![Training, sensing, factorial and actuator findings](../../evidence/analysis/findings.png)
