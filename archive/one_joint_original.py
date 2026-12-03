"""Minimal MuJoCo experiment: hidden actuator authority loss.
Install: pip install mujoco numpy matplotlib
Run: python hidden_actuator_mujoco.py
"""
import numpy as np
import mujoco
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

XML = """
<mujoco model="one_joint_fault">
  <option timestep="0.005" gravity="0 0 0"/>
  <worldbody>
    <body name="link">
      <joint name="hinge" type="hinge" axis="0 0 1" damping="0.2"/>
      <geom type="capsule" fromto="0 0 0 0.6 0 0" size="0.04" mass="1"/>
    </body>
  </worldbody>
  <actuator><motor name="motor" joint="hinge" gear="1"/></actuator>
</mujoco>
"""
DT = 0.005
DAMPING = 0.2
FAULT_TIME = 1.0
ALPHA_AFTER = 0.35
TARGET = 1.0
LIMIT = 3.0

def trial(mode, duration=5.0):
    model = mujoco.MjModel.from_xml_string(XML)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    full_mass = np.empty((model.nv, model.nv))
    mujoco.mj_fullM(model, full_mass, data.qM)
    inertia = float(full_mass[0, 0])
    ahat = 1.0
    log = []
    for _ in range(int(duration / DT)):
        t = float(data.time)
        q, v = float(data.qpos[0]), float(data.qvel[0])
        alpha = 1.0 if t < FAULT_TIME else ALPHA_AFTER
        desired_torque = 10.0 * (TARGET - q) - 3.0 * v
        assumed_alpha = (alpha if mode == "oracle" else ahat if mode == "estimated" else 1.0)
        command = float(np.clip(desired_torque / max(assumed_alpha, 0.2), -LIMIT, LIMIT))
        data.ctrl[0] = alpha * command  # hidden actuator weakening
        mujoco.mj_step(model, data)
        v_next = float(data.qvel[0])
        # Single-joint identification: I*a + b*v = alpha*command.
        if mode == "estimated" and abs(command) > 0.25:
            observed_alpha = (inertia * (v_next - v) / DT + DAMPING * v) / command
            ahat = float(np.clip(0.9 * ahat + 0.1 * observed_alpha, 0.15, 1.2))
        log.append((t, q, alpha, ahat, command))
    return np.asarray(log)

def main():
    modes = ("fixed", "oracle", "estimated")
    logs = {mode: trial(mode) for mode in modes}
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for mode, arr in logs.items():
        axes[0].plot(arr[:, 0], arr[:, 1], label=mode)
        error = np.abs(TARGET - arr[:, 1])
        after = arr[:, 0] >= FAULT_TIME
        print(f"{mode:10s} post-fault mean abs error: {error[after].mean():.4f} rad")
    axes[0].axhline(TARGET, linestyle="--", color="black", label="target")
    axes[0].axvline(FAULT_TIME, linestyle=":", color="gray")
    axes[0].set_ylabel("Joint angle (rad)")
    axes[0].legend()
    axes[1].plot(logs["estimated"][:, 0], logs["estimated"][:, 3], label="estimated authority")
    axes[1].plot(logs["estimated"][:, 0], logs["estimated"][:, 2], "--", label="true authority")
    axes[1].set_ylabel("Actuator effectiveness")
    axes[1].set_xlabel("Time (s)")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig("comparison.png", dpi=160)
    print("Saved comparison.png")

if __name__ == "__main__":
    main()
