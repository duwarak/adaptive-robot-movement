# Paired experiments on the development branch

The submitted main revision is `a8c65de`. The first five stages explicitly reconstruct missing history. The development branch preserves those commits. Each new trial uses a previously specified condition, seed and common command limit.

**Learning hypothesis.** Training on states the student actually visits should improve closed-loop tracking over a matched teacher-only control. Both methods begin with the same data, initialization, number of transitions, expert labels and gradient-update budget. Two collection rounds append either teacher-visited or student-visited states. Compare every retained model on four held-out conditions. A method that wins on validation loss alone fails this test.

**Causal hypothesis.** A healthy motor opposed by an external force can yield the same motion as a weak motor. An independently sampled simulated motor-force channel should distinguish the two in excited windows. The confidence interval assumes noise of known variance, a constant gain across the window and accurately measured commands.

**Control and actuator limits.** Cross both motion speeds with all three actuator gains. Tune PID gains on separate seeds. Compare native motor-gain reduction, a lower force ceiling and a speed-dependent torque envelope with first-order lag. Results apply to these simulated actuator models.

The [registered settings](../configs/extension-v1.json) fix the training budget, split, torque-sensor noise and factorial grid. Locked benchmark settings and model weights are preserved separately in the [baseline protocol](locked-protocol.md).
