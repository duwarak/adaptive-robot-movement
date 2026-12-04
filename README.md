# Adaptive Robot Movement Under Hidden Physical Failures

A simulated two-joint arm follows a moving target. At 2.4 seconds, the experiment can secretly weaken its shoulder motor. Can the arm use its recent commands and measured motion to estimate how much torque the motor still delivers and improve tracking?

**On three locked MuJoCo trajectories, 50% shoulder weakening raised the fixed policy's tracking error to 0.10574 rad. Online compensation brought it down to 0.03767 rad.** A healthy motor opposed by an external torque produced the same motion and the same estimated weakness. This separates what the controller can recover from what it can diagnose.

![Two MuJoCo replays at the same timestamp, showing fixed and adaptive tracking against the green reference](media/mujoco-comparison.gif)

Recorded MuJoCo joint states, seed 101, replayed through the native renderer. Both sides use the same starting state, target and motor limits. The green line shows the target pose. The injected gain label is visible only for evaluation. [MP4](media/mujoco-comparison.mp4) · [Still frame](media/mujoco-frame.png)

## Run the experiment on your laptop

Open the checkout in VS Code, select the Python environment with the [tested dependencies](requirements-tested.txt) and press **Ctrl+Shift+B**. The default build task runs five real MuJoCo simulations and prints their post-event tracking errors. The same experiment runs from a terminal.

```bash
python -m pip install -r requirements-tested.txt
python -m pip install --no-deps -e .
python -m adaptive_robot run E03 --seed 101
python -m adaptive_robot live E03 --controller adaptive
python -m adaptive_robot explore E03 --show
```

[![Five controllers at 3.00 s in the VS Code run](media/lab/V16/frame.png)](media/lab/V16/movement.mp4)

The five panels replay the same target, event, command limit and seed. In the saved VS Code run, post-event error was **0.11243 rad fixed**, **0.04021 adaptive**, **0.05654 gated**, **0.08888 PD** and **0.03643 oracle**. No controller reached the command limit. The terminal reproduction matched the raw observations and scores byte for byte. [Run manifest](evidence/vscode-E03/run.json) · [Scores](evidence/vscode-E03/scores.csv) · [Video source manifest](media/lab/V16/manifest.json)

## What changed the scientific conclusion?

At half torque, the estimator improved tracking. With an appropriately opposing external load, a healthy motor produced exactly the same angles. Across three new seeds, motion-only inference flagged both conditions in every excited window. An independent simulated motor-force reading flagged the weak motor in **36/36** windows and the healthy loaded motor in **0/36**. This result depends on the specified sensor and noise model. Hardware performance remains unmeasured.

Six new imitation policies tested whether more student-visited states improve movement. DAgger's tracking differences were small and mixed across conditions. At 10% shoulder authority and 1.7× speed, the tuned PID baseline tracked substantially better than learned compensation. The [four new investigations](experiments/E24/README.md) begin with the learning comparison. [All 28 experiment records](experiments/README.md) · [New numerical findings](evidence/analysis/) · [Sixteen movement videos](media/lab/README.md) · [Reproduction instructions](REPRODUCIBILITY.md) · [Correction report](docs/correction-report.md)

## Results from the locked test set

We committed the protocol before running 14 conditions × 7 controllers × 3 paired seeds. The table gives mean post-event joint-angle RMSE in radians. The gated controller trusts a gain fit only when its residual is small. Conventional PD wins in the friction and severe-speed cases.

| Condition | Fixed student | Adaptive | Gated | Oracle | PD |
|---|---:|---:|---:|---:|---:|
| Healthy arm | 0.03415 | 0.03415 | 0.03415 | 0.03415 | 0.04508 |
| Shoulder at 50% | 0.10574 | 0.03767 | 0.05248 | 0.03415 | 0.08315 |
| Healthy motors, viscous load | 0.28693 | 0.13740 | 0.27994 | 0.28693 | **0.07313** |
| Healthy shoulder, opposing torque proportional to command | 0.10574 | 0.03767 | 0.05248 | 0.10574 | 0.08315 |
| Shoulder at 10%, faster motion | 5.16513 | 4.72495 | 5.16505 | 4.57243 | **1.18247** |

In the healthy opposing-torque case the adaptive estimator flagged a weak shoulder for about 98% of post-event samples. In the 10%-authority, high-speed case it reached the command limit about 94% of the time. These results use one frozen trained policy. The larger fault study tests simulated execution on this arm.

[All seeds and controllers](results_locked/scores.csv) · [Means and sample deviations](results_locked/review/summary.csv) · Native trial explorer: `python -m adaptive_robot explore E03 --show` · [Reproduction and metric definitions](docs/experiment-guide.md) · [Research journal and reviewer guide](docs/reviewer-guide.md) · [Ten-project source audit](docs/reference-audit.md)

The five reconstruction commits preserve the surviving one-joint example, research report, rebuilt two-joint prototype and preliminary analytic trials. Later commits record the MuJoCo runs and new investigations. The original development history was unavailable. See [provenance](docs/provenance.md).

## Problem and hypothesis

A learned controller may not observe its true motor strength (information failure), may not generalize outside nominal training (learning failure), and may rely on a nominal command-to-motion map that no longer holds (broken assumption). We hypothesize that a bounded online gain estimator can improve tracking under multiplicative motor loss when torque headroom remains. Friction and external torque can confound the estimate, so diagnosis and recovery are distinct claims.

```mermaid
flowchart LR
 R[Target angles and derivatives] --> P[Learned policy]
 O[Measured angles and velocities] --> P
 P --> C[Scale and clip the torque command]
 E[Estimate motor effectiveness] -->|next step| C
 C -->|issued command| H[Hidden motor gain and arm dynamics]
 D[External torque or viscous friction] --> H
 H --> O
 C -->|command history| E
 O -->|motion history| E
```

## Run locally

### Opening the downloaded project

Extract the ZIP and open the folder containing this README. The file that appeared garbled in the editor, `.git/objects/02/449701769c75ed3562897aed284fcc562546cd`, is a compressed Git object. Git's integrity check passed. Its readable contents are in [the recorded damping trial with estimation enabled and compensation disabled](results/trials/damping_estimate_only.csv). The CSV records both joints' positions, targets, actuator effectiveness estimates, and motor commands over time.

Open a terminal in the project folder. The `all` command first trains a policy using the selected engine and then evaluates it. The examples use fresh directory names to preserve the included results.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.experiment all --backend mujoco --out rerun_mujoco
```

To evaluate the archived analytic policy directly in MuJoCo without retraining, run the following in PowerShell.

```powershell
New-Item -ItemType Directory rerun_transfer
Copy-Item results/policy.pt rerun_transfer/policy.pt
python -m src.experiment evaluate --backend mujoco --out rerun_transfer
```

To run the experiment on the analytic backend, use a separate directory.

```bash
python -m src.experiment all --backend analytic --out results_reproduced
```

## Earlier verified five-seed MuJoCo baseline

On December 3, 2026, `python -m pytest -q` passed all three analytic unit tests. The separate simulation command `python -m src.experiment all --backend mujoco --out results_mujoco` trained a new policy with seed 11 and completed 210 MuJoCo rollouts. Seven scenarios, six controllers and five evaluation seeds (1–5) used the same 5 ms step, 6 s trajectory and ±6.5 N·m command limit. The five seeds vary the evaluation trajectory and any injected noise. They share one trained model. The run used Windows, Python 3.11.9, MuJoCo 4.1.0, PyTorch 2.15.0+cpu and NumPy 2.4.6.

Each entry below is mean post-event joint-angle RMSE in radians across the five seeds. Lower is better. The oracle scales the learned command using the true motor gains. During the two healthy-motor disturbances those gains stay at one, so the oracle and fixed commands coincide.

| Condition from 2.4 s | Fixed | Adaptive | Oracle | Conventional PD | Adaptive gain error¹ |
|---|---:|---:|---:|---:|---:|
| Both motors healthy, no disturbance | 0.03393 | 0.03393 | 0.03393 | 0.04537 | 0.0000 |
| Shoulder delivers 50% of commanded torque | 0.10569 | 0.03786 | 0.03393 | 0.08323 | 0.0071 |
| Healthy motors, added viscous friction on both joints | 0.28792 | 0.13990 | 0.28792 | **0.07363** | **0.5554** |
| Healthy motors, −0.6 N·m shoulder torque for 0.4 s | 0.04954 | 0.03541 | 0.04954 | 0.05165 | 0.0259 |

¹ Mean absolute difference between estimated and true effectiveness, averaged over both joints, post-event time steps and seeds. Effectiveness is a fraction of commanded torque.

Under 50% motor loss, adaptation reduced the mean tracking error by **64.2%** relative to the fixed policy. The sample standard deviations were 0.00463 rad for fixed, 0.00197 for adaptive and 0.00138 for oracle. The reported post-event saturation fraction was zero for every controller and scenario. These trials therefore evaluate recovery with torque headroom.

**Why friction and external torque matter.** In the friction trial, the simulator applied a velocity-dependent torque of −0.45 times each joint's velocity. The adaptive controller cut tracking error while its gain estimates drifted far from the true value of one, and conventional PD tracked more accurately. The separate torque pulse produced a smaller gain error. Both cases show why tracking and fault diagnosis need separate measurements.

**Transfer of the archived policy.** A second 210-rollout evaluation loaded the original analytic checkpoint directly into MuJoCo. Under 50% loss its five-seed means were 0.10569 rad fixed, 0.03786 adaptive and 0.03393 oracle. Its seed-1 adaptive reduction was 63.8%. The two engines implement closely matched horizontal arm dynamics, so agreement here has limited scope.

[MuJoCo training record](results_mujoco/training.json) · [Per-seed scores](results_mujoco/summary.csv) · [Means and sample deviations](results_mujoco/aggregates.csv) · [Seed-1 traces](results_mujoco/trials/) · [Archived-policy transfer scores](results_mujoco_transfer/summary.csv)

## Preliminary analytic results from the reconstruction

In a single-seed 50% actuator-loss trial at 2.4 seconds, the fixed learned controller reached post-event joint-angle RMSE 0.10361 rad, PD 0.08193 rad, adaptive 0.03747 rad, and oracle 0.03294 rad. Estimation-only matched fixed. The adaptive result is about 63.8% lower than fixed in this particular trial, not a general guarantee.

![Tracking](results/tracking.png)
![Gain estimation](results/gain.png)
![Comparison](results/comparison.png)

42 complete single-seed raw traces and a summary are in `results/`. A five-seed evaluation was attempted but interrupted; its aggregate results were not saved. Training logs and a learned checkpoint are included. Three analytic unit tests passed.

## Architecture and reasoning

**1. Teach the nominal movement.** The target angles vary smoothly so the arm has a well-defined target velocity and acceleration at each step. A controller that knows the nominal dynamics supplies example torques. The small neural network learns to imitate them by minimizing the average squared difference between its two torque outputs and the teacher's outputs.

$$
\mathcal L(\theta) = \frac{1}{2N}\sum_{k=1}^{N}
\left\lVert \pi_\theta(o_k)-u_k^{\mathrm{teacher}}\right\rVert_2^2
$$

Here $N$ counts examples and $o_k$ contains joint state and reference information. Validation uses separate trajectories. Imitation loss measures how well the student predicts a command. Tracking error measures what happens when those commands actually move the arm.

**2. Infer delivered torque from motion.** Every 5 ms, the estimator uses the change in measured velocity to infer the torque that would explain the motion under its nominal two-link model.

$$
\widehat{\tau}_k = M(q_k)\frac{v_{k+1}-v_k}{\Delta t} + C(q_k,v_k)
$$

$M$ describes the arm's inertia and $C$ accounts for velocity-dependent forces. An external torque also changes velocity, so this inference can attribute some of that torque to the motors.

**3. Estimate and compensate on the next command.** For each motor $i$, fit a gain to the last 60 issued commands and inferred torques. Commands with too little combined energy leave the previous estimate in place. The implementation bounds the estimate to $[0.2,1.2]$.

$$
\hat a_i = \frac{\sum_{k\in W} u_{i,k}\widehat{\tau}_{i,k}}
                  {\sum_{k\in W} u_{i,k}^{2}},
\qquad
u_{i,\mathrm{next}} = \operatorname{clip}\!\left(
 \frac{u^{\mathrm{base}}_{i,\mathrm{next}}}{\max(\hat a_i,0.2)},-6.5,6.5\right)
$$

If the inferred gain is 0.5, the adaptive controller requests twice the base torque until it reaches the command limit. The fixed controller assumes a gain of one. The oracle receives the true gain. Each uses the same learned policy, target, initial state, and per-motor limit within a matched trial. The estimation-only controller records the estimate while sending the fixed policy's commands.

**4. Score movement and diagnosis separately.** Tracking error combines both joints after the event. For $T$ post-event samples and two joints, the reported error in radians is

$$
\mathrm{RMSE} = \sqrt{\frac{1}{2T}
\sum_{k\in\mathrm{post}}\sum_{i=1}^{2}(q_{i,k}-q^\star_{i,k})^2}.
$$

The scorer also records command saturation and mean absolute gain error. In the friction-only and external-torque-only trials the true gains stay at one, so an estimate that drifts away from one measures misattribution even if tracking improves.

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

The experiment covers supervised imitation learning and simulated, horizontal, two-joint motion without gravity or contact. Hardware performance, humanoid balance, dry friction and generalization across independent training runs remain open questions. Saturation was observed in the faster stress tests. The surviving [one-joint script](archive/one_joint_original.py) documents the starting point. AI assistance was used in the reconstruction, benchmark implementation, analysis and documentation.

![Fault severity, physical limits and false alarms](results_locked/review/conditions.png)

Means across seeds 101–103. Severe loss and higher motion speed are combined in the last condition. [Diagnostic time series](results_locked/review/diagnosis.png) · [Physical assumptions and observation ambiguity](docs/science.md) · [Training and transfer figures](results_locked/review/learning.png)

The repository currently supplies no explicit reuse license. Upstream studies, software and the supplied research report retain their respective rights and attribution. [Release checks and verification commands](docs/release-checks.md)
