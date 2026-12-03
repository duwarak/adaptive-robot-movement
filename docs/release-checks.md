# Verification record

The full evidence check reopened the tracked project files and reran 42 analytic reference trials, 210 MuJoCo trials with the MuJoCo-trained policy, 210 MuJoCo trials with the archived analytic checkpoint, 294 locked MuJoCo trials, and 18 learning-coverage evaluations. These 774 executions are a replay of the evidence; they do not add independent seeds to any reported result.

The test suite passed 15 tests, including integration against MuJoCo's own mass matrix and bias forces, six-controller trace parity, command clipping, clock alignment, and an indistinguishable healthy-motor disturbance. All recorded model checkpoints loaded and executed. The PDF contains 15 readable pages. The GIF and MP4 decoded in full. The original one-joint example also ran separately using MuJoCo 3.2.7.

The documentation math was compiled with MathJax. Display formulas were rendered to images and inspected. This caught a factor-of-two discrepancy between the old design note and the two-output PyTorch loss; the design note now matches the implementation. Both Mermaid diagrams passed syntax validation. The offline explorer was exercised across every condition and metric filter and checked against a saved simulation value.

For an independent check, install the tested requirements and run the following from a Git checkout:

```bash
python -m pytest -q
python -m src.verify --report ../robot-verification.json
git fsck --full
```

The verification report lists the checked file paths, their SHA-256 hashes, file-specific checks and replay counts. Text-file hashes describe their on-disk bytes; Git can convert line endings on a Windows checkout. Output timing varies by machine. The math rendering check verifies local rendering; GitHub controls the final hosted layout.
