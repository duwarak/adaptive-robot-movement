# Experiment record — reconstruction

This historical record ends at reconstruction commit `a65c6be`. Its pending items describe that point in time. The [subsequent experiment journal](reviewer-guide.md) and [MuJoCo training and evaluation](../results_mujoco/) record later completed work.

- Stage 1: preserved surviving one-joint code and supplied research memo. Original full directory and original history missing.
- Stage 2: implemented two-joint model, smooth reference, computed-torque teacher and PD baseline. Three analytic tests passed (mass positivity, known-gain recovery, clipping).
- Stage 3: trained behavioral-cloning policy with 11,200 training examples and 2,400 validation examples. Held-out MSE decreased from 2.864635 to 0.000705178. Low action error does not itself prove closed-loop success.
- Stage 4: implemented six controllers and seven scenarios. For seed 1, the 50% motor-loss trial produced 0.10361 rad fixed, 0.03747 adaptive and 0.03294 oracle. Estimation-only equals fixed because commands are not altered.
- Stage 5: saved 42 complete single-seed traces, summary, figures and documentation. Five-seed run was interrupted; missing or partial single-seed noise traces were rerun. Do not claim multi-seed statistics. Disturbance, damping, noise and severity experiments are in the summary and raw traces. Earlier reported results were not imported because the source files were unavailable.
- Pending: MuJoCo execution and video. MuJoCo was unavailable in the reconstruction environment. Run locally and report separately.

These commits record real reconstruction milestones, not the unrecoverable original Git history.
