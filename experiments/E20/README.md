# E20 · Reproduce a frozen evaluation

The independent run reproduced all 294 trials. The score CSV and all 14 compressed condition archives matched byte for byte in the Windows checkout.

[![Recorded movement](../../media/lab/V16/frame.png)](../../media/lab/V16/movement.mp4)

```bash
python -m adaptive_robot run E20 --out runs/E20-repeat
```

[Measured results](../../evidence/reproduction.json) · [Baseline protocol](../../docs/experiment-guide.md) · [Implementation](../../adaptive_robot/investigate.py) · [Research equations](../../docs/science.md) · [Study index](../README.md)
