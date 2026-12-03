# How to read and reproduce the experiments

Use Python 3.11 on a CPU. From the repository root on Windows, the following commands use a new environment and write fresh output directories. The media extras supply the font, image and video encoders. MuJoCo renders offscreen using OpenGL.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-tested.txt
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m src.challenge --out rerun_locked
.\.venv\Scripts\python -m src.figures --run rerun_locked --out rerun_review
.\.venv\Scripts\python -m src.demo --run rerun_locked --out rerun_media
.\.venv\Scripts\python -m src.diagnostics --out rerun_diagnostics
```

The primary pipeline needs NumPy, MuJoCo, Matplotlib and CPU PyTorch. GPU acceleration is unnecessary for a 4,994-parameter model running one arm at a time. Install a platform-supported PyTorch variant if needed and record the version when comparing. If the graphics driver cannot create an offscreen context, the headless benchmark and charts still run. Use the included GIF/MP4 until the OpenGL context works. A benchmark output directory must be new so preserved scores cannot be accidentally mixed with a rerun.

The frozen evaluation uses the original checkpoint linked by SHA-256 in the protocol. Load it with `src.learn.load_policy`; it reconstructs the architecture and reads tensor weights on CPU. `python -m src.experiment all --backend mujoco --out rerun_training` trains and evaluates from initialization. An independent run can use the same seeds and protocol with minor numerical differences across libraries. Exact byte equality of serialized checkpoints across platforms is not assumed.

The unchanged one-joint source in `archive/` uses the earlier MuJoCo mass-matrix binding. It was run separately with MuJoCo 3.2.7. In a separate environment install `mujoco==3.2.7 numpy matplotlib`, then execute that script from an empty output folder. It writes its own `comparison.png`. The two-joint portfolio uses MuJoCo 4.1.0.

For a complete local evidence check from a clean Git checkout, run `python -m src.verify --report ../robot-verification.json` after installing the tested requirements. It opens every tracked file and replays the archived and new simulation scores. The resulting JSON names each file, its checksum and the check performed.

## Study index

| Study | Intervention, reference group and evidence |
|---|---|
| E01 / E02 | Nominal dynamics. Compare PD, computed-torque teacher and frozen student. The teacher labels motor torques; the student is scored in autonomous closed loop. |
| E03 / E04 / E05 | Shoulder effectiveness changes to 0.7, 0.5 or 0.3. A separate 1.2 s ramp reaches 0.5. All modes use the same 6.5 N·m limit. |
| E06 / E07 / E08 | Compare a 0.4 s external torque pulse, viscous friction, and 50% weakening with Gaussian observation noise. Only the third condition has weak actuation. Noise standard deviation is 0.001 in each sensor's native units. |
| E09 / E10 / E11 | Four-step command delay (20 ms); 1.4× link masses and inertias; and combined damping, 50% gain and two-step delay. Inertia changes from reset. Other perturbations start at 2.4 s. |
| E12 / E13 / E14 | Estimation without compensation, the fixed student, PD, computed torque, adaptive and privileged oracle separate the effects of estimation and command changes. The PD gains are fixed across cases; no exhaustive tuning study is claimed. |
| E15 | Original analytic seed-1 traces and MuJoCo replay of the same archived checkpoint under the corresponding conditions. The near-identical nominal physical models make this a numerical cross-check. |
| E16 | CPU inference, estimator and combined timing, including p95 and maximum, and peak Python-traced allocations. A separate nominal-only training run is timed. These are desktop measurements outside a hard real-time loop. |
| E17 / E18 | References at 1.45× speed with 50% authority and 1.7× speed with 10% authority. They test a composite physical challenge. Separating speed and severity needs a factorial sweep. |
| E19 / E20 | Residual-gated inverse scaling versus always-on adaptation on a prospectively locked set. The gate and all counterexamples remain visible after evaluation. |
| E21 | Two training conditions with equal number of examples and updates, one initialization, three fresh paired development seeds. Both checkpoint files and validation logs are retained. |
| E22 | Replay fixed-policy data under alternative windows, forgetting weights, energy thresholds and gain floors. These are open-loop estimation results; each recorded action sequence is held constant. |

**Inputs.** [Frozen conditions and seeds](../configs/locked-v1.json) · [Pre-run hypotheses](locked-protocol.md) · [Training record](../results_mujoco/training.json). The new runner records its Git commit, protocol, library versions, time and trace field order in [run metadata](../results_locked/run.json).

**Outputs.** [All per-trial scores](../results_locked/scores.csv) · [Across-seed means and sample deviations](../results_locked/review/summary.csv) · [One trace archive per condition](../results_locked/trials/) · [Coverage](../results_diagnostics/coverage.csv) · [Estimator sensitivity](../results_diagnostics/sensitivity.csv) · [Timing](../results_diagnostics/profile.json). Each compressed archive stores seven controllers × three seeds, 1,200 timestamps and 25 fields. For example `np.load("results_locked/trials/loss50.npz")["adaptive_101"]` returns the first locked adaptive trial. Raw positions and target correspond to the beginning of the interval. The documented estimated gain and the measured next velocity include that interval's response and become available at its end.

## Measures and units

| Measure | Definition and interpretation |
|---|---|
| Post-event joint RMSE / MAE / maximum | Across both joints and all samples from 2.4 s onward. RMSE weights large errors more; the maximum exposes isolated divergence. Units are radians. |
| Endpoint mean | Mean Euclidean distance between actual and target tips. Forward kinematics uses 0.60 m and 0.45 m link lengths and cumulative joint angles. |
| Pre-event RMSE | Computed from the recorded joint state before 2.4 s for comparison with post-event drift. Uses float32 archived samples. |
| Continuity | RMS finite-difference jerk (rad/s³), and mean absolute per-joint command change per 5 ms sample (N·m). Discrete derivatives depend on timestep; noise in sensing can influence commands. |
| Gain error and healthy alarm fraction | Mean absolute error across gains, and fraction of eligible shoulder samples with estimate < 0.8 when true gain ≥ 0.8. Fixed and oracle have no live estimator, so their diagnostic entries are empty. The ramp includes an intermediate interval above threshold. |
| Alarm delay and misses | From true threshold crossing to the **first** below-threshold estimate in a run lasting at least 20 samples. Estimates arrive at interval end. A live 20-sample confirmation would arrive another 95 ms later. Missing detections are flagged separately. |
| Gating and prediction | Gate-open rate averages both joint masks. Prediction RMSE compares measured next velocity against nominal next velocity given the issued torque (rad/s). Small residuals may fit several causes. |
| Saturation | Fraction of times either issued command reaches ±6.5 N·m. Delivered torque can be much lower. A finite-state and command-bound monitor checks every locked trajectory independently. |
| Exploratory recovery and completion | Post-hoc rules in the figure script use instantaneous joint RMS > 0.08 rad as an excursion, followed by 40 samples ≤ 0.08 rad as a return. Return time is measured from the event to the **start** of this interval. No excursion and no return are distinguished by the excursion flag. Completion means final 0.5 s RMSE ≤ 0.08 rad. These thresholds are descriptive. |
| Variability | Means, sample standard deviations and paired seeds. With three trajectories and one main training seed, sample spread describes these cases. It does not quantify variation over training runs or real robots. |

A separate energy-use claim would require consistent accounting for delivered work and losses. The arm has no joint stops, upright stability requirement, electrical motor model or hardware safety monitor. Those measures have no physical reference in this experiment.
