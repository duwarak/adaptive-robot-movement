# Reproduce the research lab

Use a checkout or extract the history-preserving ZIP. Run commands in the directory that contains this file. Tested locally with Windows x64, Python 3.11.9, CPU PyTorch and MuJoCo 4.1.0. Live display uses a desktop OpenGL context. Video recording uses the native renderer and FFmpeg. Numerical runs need no GPU. The project reads its archived models and configurations from the checkout.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-tested.txt
.\.venv\Scripts\python -m pip install --no-deps -e .
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m adaptive_robot run E03 --seed 101
```

In VS Code install the Python extension, open the project folder, choose that interpreter and press **Ctrl+Shift+B**. In the following examples, `python` refers to the selected environment. Write to a new output directory for each experiment. Interactive plots use a Matplotlib desktop backend. Offscreen recording also requires an available OpenGL context.

| Purpose | Command |
| --- | --- |
| Browse or inspect a study | `python -m adaptive_robot list` or `python -m adaptive_robot describe E23` |
| Run a paired movement trial | `python -m adaptive_robot run E03 --seed 101` |
| Vary available torque | `python -m adaptive_robot run E03 --fault-strength 0.3 --seed 101` |
| Replay in the native viewer | `python -m adaptive_robot replay E03 --controller adaptive` |
| Step fresh physics in the native viewer | `python -m adaptive_robot live E03 --controller adaptive` |
| Examine both joints, commands, motor torque, residual and gain | `python -m adaptive_robot visualize E03 --show` |
| Record a fresh offscreen video | `python -m adaptive_robot record E03 --fresh --headless --fps 15 --camera close --format mp4 --out runs/movie` |
| Reproduce all 294 locked trials | `python -m adaptive_robot benchmark --out runs/locked` |
| Verify files, decode media and replay measurements | `python -m adaptive_robot verify --report verification.json` |
| Refit a retained student | `python -m adaptive_robot train --method dagger --seed 11 --out runs/dagger-11` |
| Rerun sensors, PID tuning, speed × gain and actuator studies | `python -m adaptive_robot.studies --out runs/mechanics` |
| Recreate the four-panel summary from retained raw results | `python -m adaptive_robot.analysis --out runs/analysis` |
| Rebuild selected movement clips | `python -m adaptive_robot.gallery V01 V09 V11 V16 --out runs/media` |

For all six training runs in PowerShell:

```powershell
foreach ($seed in 11,23,37) {
    foreach ($method in 'behavioral-cloning','dagger') {
        python -m adaptive_robot train --method $method --seed $seed --out "runs/$method-$seed"
        if ($LASTEXITCODE) { throw "Training failed" }
    }
}
```

In Git Bash with the environment active, use `bash scripts/setup.sh`, `bash scripts/run_experiment.sh E03`, `bash scripts/reproduce.sh` and `bash scripts/verify.sh`. Raw movement arrays record angles in radians, velocities in rad/s and torque in N m. They store pre-transition position and velocity with the issued command and subsequent observed velocity. The estimator update in that row affects the following command. The [locked schema](results_locked/run.json) enumerates every column. The [specialized experiments](experiments/README.md) include the matched two-backend, timing, sensitivity and causal-ambiguity tests.

The printed RMSE averages squared angular errors across both joints and samples from 2.4 s onward before taking the square root. Acquisition logs, seed splits and the two frozen protocols preserve the original assumptions. Small numerical differences are possible on a different BLAS implementation or physics engine version.
