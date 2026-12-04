# MuJoCo recordings

Each clip uses native MuJoCo rendering and a common clock for every panel. The snapshots show a frame near the middle of each replay. Each adjacent manifest identifies the model, source arrays, timing and output hashes. The green trace is the desired pose.

| Video | Physical question |
| --- | --- |
| [V01 · Single-joint fixed control](V01/movement.mp4) | [Frame](V01/frame.png) · [Manifest](V01/manifest.json) |
| [V02 · Coordinated two-joint motion](V02/movement.mp4) | [Frame](V02/frame.png) · [Manifest](V02/manifest.json) |
| [V03 · Computed-torque expert](V03/movement.mp4) | [Frame](V03/frame.png) · [Manifest](V03/manifest.json) |
| [V04 · Nominal-only learned control](V04/movement.mp4) | [Frame](V04/frame.png) · [Manifest](V04/manifest.json) |
| [V05 · Training with broader observation coverage](V05/movement.mp4) | [Frame](V05/frame.png) · [Manifest](V05/manifest.json) |
| [V06 · Half shoulder torque](V06/movement.mp4) | [Frame](V06/frame.png) · [Manifest](V06/manifest.json) |
| [V07 · Fixed and adaptive compensation](V07/movement.mp4) | [Frame](V07/frame.png) · [Manifest](V07/manifest.json) |
| [V08 · Estimating without compensating](V08/movement.mp4) | [Frame](V08/frame.png) · [Manifest](V08/manifest.json) |
| [V09 · Three matched weakening levels](V09/movement.mp4) | [Frame](V09/frame.png) · [Manifest](V09/manifest.json) |
| [V10 · External torque pulse](V10/movement.mp4) | [Frame](V10/frame.png) · [Manifest](V10/manifest.json) |
| [V11 · Two causes with identical motion](V11/movement.mp4) | [Frame](V11/frame.png) · [Manifest](V11/manifest.json) |
| [V12 · Friction and false diagnosis](V12/movement.mp4) | [Frame](V12/frame.png) · [Manifest](V12/manifest.json) |
| [V13 · Residual-gated compensation](V13/movement.mp4) | [Frame](V13/frame.png) · [Manifest](V13/manifest.json) |
| [V14 · PD and adaptation under friction](V14/movement.mp4) | [Frame](V14/frame.png) · [Manifest](V14/manifest.json) |
| [V15 · Severe loss at higher speed](V15/movement.mp4) | [Frame](V15/frame.png) · [Manifest](V15/manifest.json) |
| [V16 · Five controllers from the laptop's VS Code run](V16/movement.mp4) | [Frame](V16/frame.png) · [Manifest](V16/manifest.json) |

```bash
python -m adaptive_robot.gallery V01 V05 V09 V11 V16 --out runs/media
python -m adaptive_robot record E03 --source evidence/vscode-E03 --format gif --out runs/paired-gif
```

V01 is a fresh run of the archived single-joint fixed-control law. V04 and V05 replay new closed-loop trials of the actual archived checkpoints. The other comparisons use the registered MuJoCo trials or the preserved VS Code run. V05 tests broader teacher-state coverage. The separate DAgger comparison is in [E24](../../experiments/E24/README.md).
