# Design decisions and mathematical formulation

Research precedents from the supplied report: [RMA](https://arxiv.org/abs/2107.04034), [UP-OSI](https://arxiv.org/abs/1702.02453), [ASAP](https://arxiv.org/abs/2502.01143), and [actuator fault identification](https://doi.org/10.1109/IROS.2005.1545370). These precedents do not validate this implementation.

## Dynamics — `nominal`, `Analytic.step`, `MuJoCo.step`

$$M(q)\ddot q+C(q,\dot q)=A_tu_t+\tau_{ext,t}$$

Here $q$ denotes joint angle, $M$ mass matrix, $C$ velocity-dependent torque, $u$ clipped command, and $A_t=\operatorname{diag}(a_1,a_2)$ hidden actuator effectiveness. Gravity and contact are omitted to isolate the mechanism. Full humanoid balance was deferred for scope.

## Motion and teacher — `reference`, `teacher`, `pd`

$$u^*=M(q)[\ddot q^*+K_p(q^*-q)+K_d(\dot q^*-\dot q)]+C(q,\dot q)$$

The reference has continuous position, velocity and acceleration. Computed torque supplies demonstration labels. Ordinary PD supplies a conventional baseline; it is not guaranteed optimally tuned. Step targets could introduce abrupt tracking transients.

## Training — `dataset`, `features`, `train`

$$
\mathcal L=\frac{1}{2N}\sum_{t=1}^{N}\left\lVert\pi_\theta(o_t)-u_t^\star\right\rVert_2^2
$$

PyTorch averages squared error over both torque outputs and all examples. The factor of two accounts for the two joints. Before applying gain compensation, the entry point clips the requested base torque to the shared command limit.

The 10-input MLP has two 64-unit tanh layers and two torque outputs. Teacher labels cover demonstrated and perturbed states; separate trajectories supply validation. This is supervised learning, not DAgger or RL. Large RL training was deferred to avoid unnecessary complexity and compute.

## Estimation — `Estimator.update`, `compensate`

$$\hat\tau_t=M(q_t)\frac{\dot q_{t+1}-\dot q_t}{\Delta t}+C(q_t,\dot q_t)$$

$$\hat a_i=\frac{\sum_{t\in W}u_{i,t}\hat\tau_{i,t}}{\sum_{t\in W}u_{i,t}^2}$$

The estimator consumes the actual clipped request and observed response, not the true gain. It uses 60 samples and an excitation threshold. Least squares estimates two scalar gains without training another network; a mere threshold detects but does not estimate gain. Model errors and unknown disturbances can bias it.

$$
\bar u_{i,t}=\operatorname{clip}(\pi_i(o_t),-6.5,6.5),\qquad
u_{i,t}=\operatorname{clip}\left(\frac{\bar u_{i,t}}{\max(\hat a_i,0.2)},-6.5,6.5\right).
$$

Compensation uses the preceding estimate and obeys equal torque limits for all methods. It cannot overcome insufficient physical authority. The oracle has privileged gain information and is a reference, not a proof of optimal control.

## Evaluation — `rollout`, `evaluate`

The experiment injects hidden loss at 2.4 s; only oracle and scoring see the true gain. Identical conditions, references and limits are applied. Estimation-only isolates compensation. Added damping, external torque and noise challenge the estimator's attribution. Report post-event RMSE, saturation and gain MAE, not merely reward or a video.
