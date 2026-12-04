# What the arm can infer from motion

A person relying on a robot arm cares whether it follows its path after its mechanics change. A robot that compensates well can still give the wrong maintenance diagnosis. This project measures tracking and diagnosis separately.

## From observation to action

The measured state is $x=[q_1,q_2,v_1,v_2]^\top$, with radians and radians per second. The policy also sees position and velocity errors and desired acceleration, giving ten features. The gain, external torque and link mass remain hidden. Each sample is 5 ms. A sliding history can reveal a change when the current pose alone cannot.

$$
M(q)\ddot q + c(q,v) + g(q) + F(v) = A u + d,\qquad
A=\operatorname{diag}(a_1,a_2).
$$

$M$ converts angular acceleration to torque. The vector $c$ contains velocity-dependent inertial forces, $g$ gravity torque, $F$ friction torque and $d$ an external load, all in N·m. For this horizontal arm gravity vanishes. A friction trial implements $-F(v)$ as an equivalent applied load. The nominal estimator assumes nominal inertia and zero extra load. Uniformly increasing both link masses and inertias perturbs the plant while the estimator retains its nominal model. [Plant](../src/dynamics.py) · [Perturbations](../src/challenge.py)

Take any diagonal change $\Delta$. Two physical explanations yield identical generalized torque when

$$
(A+\Delta)u+(d-\Delta u)=Au+d.
$$

Starting from the same state, a deterministic plant then produces the same next state. Inductively a controller seeing only that history also issues identical commands. In the matched demonstration a weak shoulder receives $0.5u_1$. The healthy shoulder receives $u_1$ and an external load of $-0.5u_1$. Sensors alone cannot distinguish those cases. The deliberately command-correlated load is a mathematical counterexample; the independent pulse and viscous load test different mechanisms. Independent load or motor-torque measurements could break the equivalence. [Leakage and equivalence tests](../tests/test_challenge.py)

## Why retain the classical controllers?

PD applies proportional feedback to position error and derivative feedback to velocity error. The teacher first asks for a corrective acceleration, then converts it to torque using nominal inertia and bias. It supplies labels and remains an independent baseline. A slower or smaller training error alone cannot establish closed-loop superiority. Integral action could remove sustained bias, but introduces windup at saturation and needs a separate matched tuning study. [Controllers and gains](../src/controllers.py)

$$
u_\mathrm{PD}=K_p(q^\star-q)+K_d(v^\star-v),\qquad
u_\mathrm{teach}=M(q)\left[\ddot q^\star+K_p'(q^\star-q)+K_d'(v^\star-v)\right]+c(q,v).
$$

In direct PD the gains convert radians and rad/s into N·m. Inside computed torque the gains convert errors to rad/s². The teacher and learned policies share the same external command cap.

## Learning and data coverage

```mermaid
flowchart TD
  T[Computed-torque teacher] --> D[Nominal demonstrations and perturbed state labels]
  D --> B[Train student using supervised torque loss]
  V[Separate validation trajectories] --> L[Validation loss]
  B --> L
  B --> P[Freeze model weights and checksum]
  P --> E[Matched physical trials and evaluation seeds]
  F[Fault timing and plant parameters] --> E
  E --> A[Score tracking and diagnostic error separately]
  E --> M[Replay recorded states and commands]
```

The student uses two 64-unit tanh layers and 4,994 parameters. Training uses Adam, 120 epochs, 28 demonstration trajectories and 6 separate validation trajectories. State perturbations generate nearby positions and velocities that the teacher labels again. The nominal-only ablation keeps identical random draws, input count, update budget and validation split, duplicating nominal examples where the primary version uses perturbed states. It isolates that coverage decision for one initialization. DAgger would query the teacher at states reached by the student and aggregate them across rounds. The current data consist of teacher rollouts and perturbed samples. [Training](../src/learn.py) · [Coverage experiment](../results_diagnostics/coverage.csv) · [Ross, Gordon and Bagnell](https://arxiv.org/abs/1011.0686)

## Estimation, residual gating and feasibility

The finite difference yields an inferred joint torque $\hat\tau$. Fitting one gain per joint over a window of $W$ samples gives

$$
\hat\tau_k=M(q_k)(v_{k+1}-v_k)/\Delta t+c(q_k,v_k),\qquad
\hat a_i=\frac{\sum_k u_{ik}\hat\tau_{ik}}{\sum_k u_{ik}^2}.
$$

The quotient minimizes the sum of squared torque residuals. It is dimensionless. The implementation retains the previous estimate when command energy is insufficient and clips the fitted gain to $[0.2,1.2]$. The optional gate checks a normalized residual per joint. It uses only completed transitions when choosing the next action.

$$
\rho_i=\frac{\lVert\hat\tau_i-\hat a_i u_i\rVert_2}{\max(\lVert\hat\tau_i\rVert_2,10^{-9})},\qquad
u_i^\mathrm{cmd}=\operatorname{clip}\!\left(u_i^\mathrm{base}/\max(\tilde a_i,0.2),-6.5,6.5\right).
$$

For gated adaptation, $\tilde a_i=\hat a_i$ when the energy is sufficient and $\rho_i\leq0.2$; otherwise it equals one. The residual is a fit statistic. The paired false-diagnosis case fits the wrong physical explanation equally well. Sensor differencing also amplifies noise. A shorter window adapts more rapidly but uses fewer samples. Our implementation recomputes sums in $O(WJ)$ time and stores $O(WJ)$ values for $J=2$ joints. Recursive least squares could reduce repeated sums and apply forgetting, while a Kalman model requires noise and process assumptions. A disturbance observer can estimate net unmodelled torque without insisting on a motor cause. [Estimator](../src/estimator.py) · [Sensitivity replay](../results_diagnostics/sensitivity.csv)

A motor with gain $a_i$ and a command cap of 6.5 N·m can deliver at most $6.5a_i$ N·m. At 10% authority this is 0.65 N·m. The oracle knows the true gain but shares the same 0.2 compensation floor and the same cap. Its tracking is a comparison under this specific control law. Neither contact forces nor joint stops are modeled. Angle error is unwrapped, so a large value in the severe trial can represent multiple radians of divergence.

## Scientific precedents and scope

| Primary work | What its evidence contributes to this design |
|---|---|
| [Kumar et al., RMA (2021)](https://arxiv.org/abs/2107.04034) | A learned adaptation module uses recent experience to support a quadruped on varied terrain. Our model-based fit sacrifices breadth for an inspectable two-parameter inference. |
| [Yu et al., UP-OSI (2017)](https://arxiv.org/abs/1702.02453) | A universal policy consumes dynamics parameters estimated from state and action history. We freeze a nominal policy and vary only command scaling, making attribution easier to test. |
| [De Luca and Mattone, actuator FDI (2003)](https://diag.uniroma1.it/~labrob/pub/papers/ICRA03_FDI.pdf) | Generalized-momentum residuals provide a model-based route to fault detection and isolation. Our acceleration fit assumes sufficiently reliable velocities, and explicitly tests an indistinguishable disturbance. |
| [Peng et al., dynamics randomization](https://arxiv.org/abs/1710.06537) and [Johannink et al., residual RL](https://arxiv.org/abs/1812.03201) | Training across dynamics or learning additive corrections are alternatives. They change the training budget and the intervention under test. They were not measured against this arm. |
| [He et al., ASAP (2025)](https://arxiv.org/abs/2502.01143), [CROSSER](https://ieeexplore.ieee.org/document/11231381/) and [MOSAIC](https://arxiv.org/abs/2602.08594) | Simulator mismatch and hardware-specific residual corrections require explicit evaluation. Our analytic–MuJoCo comparison deliberately uses almost matching dynamics and supplies no hardware transfer evidence. |
| [SIMPLER](https://arxiv.org/abs/2405.05941) and [HumanoidBench](https://arxiv.org/abs/2403.10506) | Paired physical evaluation and broad humanoid benchmarks respectively illustrate the evidence that a small fixed-base tracking test cannot supply. |
| [DeepMimic](https://arxiv.org/abs/1804.02717), [AMP](https://arxiv.org/abs/2104.02180) and [LocoMuJoCo](https://github.com/robfiras/loco-mujoco) | Motion imitation can involve reinforcement learning, discriminators or whole-body datasets. Here supervised teacher torques and analytic reference trajectories isolate hidden actuation from motion retargeting and balance. |

## Development-branch extensions

The [torque-sensor uncertainty calculation, learning protocol and actuator models](development-math.md) describe the later experiments that test the open questions above.
