# Prosthetic Grip Force Control

A biomedical engineering course project comparing a linear force ramp, two-input Mamdani fuzzy control, and multi-factor fuzzy control in a simulated prosthetic gripper.

## Run the project

Clone this repository or download and extract its ZIP. From the repository root, run the following with Python 3. The project uses only the standard library.

```sh
python3 grip-control/extended.py
```

The full experiment tests all three strategies on the same 10,000 scenarios. On the project machine, 30,000 controller runs and CSV writing took about one minute. For a quick check with 128 paired trials:

```sh
python3 grip-control/extended.py --repeats 2 --output preview-results
```

After the full run, open `grip-control/extended-results/report.html` in a browser. It shows success rates and interactive force, slip, compression, load, and friction curves. The run also generates `metrics.csv`, `results.md`, and `strategy-success-rates.svg` in the same directory. Preview outputs go to `preview-results/`.

## Results and documentation

- [Project report](project-report.md) covers the control design, benchmark, limitations, and references.
- [Reproduced benchmark](grip-control/extended-results/results.md) contains the published simulation summary and [bar chart](grip-control/extended-results/strategy-success-rates.svg).
- [中文运行说明](grip-control/EXTENDED.md) explains the experiment and how to inspect the outputs.
- [Initial six-case simulation](grip-control/README.md) describes the earlier baseline experiment.

| Strategy | Successful grasps | Success rate |
|---|---:|---:|
| Linear force ramp | 3,730 / 7,808 | 47.77% |
| Two-input fuzzy control | 3,975 / 7,808 | 50.91% |
| Multi-factor fuzzy control | 4,960 / 7,808 | 63.52% |

The success denominator is the same 7,808 statically feasible trials for all three strategies. A successful grasp meets the slip, stability, force, and compression criteria.
