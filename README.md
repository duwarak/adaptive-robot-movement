# Adaptive Robot Movement Under Hidden Physical Failures

A Python/MuJoCo research prototype studying whether lightweight online actuator-effectiveness estimation can preserve learned movement after hidden actuator weakening. **This is a newly reconstructed repository. The previous project directory and original Git history could not be recovered.** The measured results in this package use a separate analytic physics backend; the MuJoCo backend is supplied but not yet verified.

## Problem and hypothesis

A learned controller may not observe its true motor strength (information failure), may not generalize outside nominal training (learning failure), and may rely on a nominal command-to-motion map that no longer holds (broken assumption). We hypothesize that a bounded online gain estimator can improve tracking under multiplicative motor loss when torque headroom remains. Friction and external torque can confound the estimate, so diagnosis and recovery are distinct claims.

```mermaid
flowchart LR
 R[Target motion] --> P[Learned policy]
 O[Joint observations] --> P
 P --> C[Bounded compensation]
 E[Online gain estimate] --> C
 C --> H[Hidden actuator and physics]
 H --> O
 C --> E
 O --> E
```

## Run locally

### Opening the downloaded project

Extract the ZIP and open the folder containing this README. The file that appeared garbled in the editor, `.git/objects/02/449701769c75ed3562897aed284fcc562546cd`, is a compressed Git object. Git's integrity check passed. Its readable contents are in [the recorded damping trial with estimation enabled and compensation disabled](results/trials/damping_estimate_only.csv). The CSV records both joints' positions, targets, actuator effectiveness estimates, and motor commands over time.

Open PowerShell or a terminal in the extracted folder. Python 3.10+ is recommended.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.experiment all --backend mujoco --out results_mujoco
```

To reproduce the analytic-backend study separately:

```bash
python -m src.experiment all --backend analytic --out results_reproduced
```

## Results: analytic backend only

In a single-seed 50% actuator-loss trial at 2.4 seconds, the fixed learned controller reached post-event joint-angle RMSE 0.10361 rad, PD 0.08193 rad, adaptive 0.03747 rad, and oracle 0.03294 rad. Estimation-only matched fixed. The adaptive result is about 63.8% lower than fixed in this particular trial, not a general guarantee.

![Tracking](results/tracking.png)
![Gain estimation](results/gain.png)
![Comparison](results/comparison.png)

42 complete single-seed raw traces and a summary are in `results/`. A five-seed evaluation was attempted but interrupted; its aggregate results were not saved. Training logs and a learned checkpoint are included. Three analytic unit tests passed.

## Architecture and reasoning

| Component | Purpose and rationale |
|---|---|
| `model/two_link.xml` | Fixed-base horizontal two-joint robot to isolate actuator dynamics from balance and contact. |
| `src/dynamics.py` | Analytic rigid-body dynamics and separate MuJoCo adapter. |
| `src/trajectory.py` | Smooth sinusoidal pose transitions rather than step changes. |
| `src/controllers.py` | Computed-torque teacher and conventional PD baseline. |
| `src/learn.py` | Small behavioral-cloning MLP and trajectory-level validation. |
| `src/estimator.py` | Sliding-window least squares and bounded inverse-gain compensation. |
| `src/experiment.py` | Matched fault tests, oracle, estimation-only ablation, raw logs. |
| `tests/test_core.py` | Mass positivity, known-gain recovery, and saturation checks. |

[Design equations and alternatives](docs/design.md) · [Experiment record](docs/experiments.md) · [Provenance](docs/provenance.md) · [Research report supplied by applicant](docs/research-report.pdf)

## Scope and limitations

This project demonstrates supervised imitation learning, not reinforcement learning. It does not demonstrate humanoid balance, real-robot safety, or uniquely identifying faults under arbitrary disturbances. MuJoCo execution and simulation video remain pending. The original surviving one-joint script is under `archive/`. The new Git history documents actual reconstruction steps, not recovered historical commits. AI assistance was used; represent authorship and skills accurately.
