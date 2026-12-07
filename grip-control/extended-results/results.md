# Grip control simulation results

The three strategies each ran on **10,000 paired trials** (30,000 controller runs). Each success rate uses the same **7,808 statically feasible trials**. Simulation and CSV writing took **59.14 s** on the machine that ran this experiment.

![Overall grasp success rates for the three strategies](strategy-success-rates.svg)

| Strategy | Feasible trials | Successful grasps | Success rate | Drops | Compression violations |
|---|---:|---:|---:|---:|---:|
| Linear force ramp | 7,808 | 3,730 | 47.77% | 3,554 | 430 |
| Two-input fuzzy control | 7,808 | 3,975 | 50.91% | 17 | 3,829 |
| Multi-factor fuzzy control | 7,808 | 4,960 | 63.52% | 109 | 2,840 |

## Performance by condition

| Condition | Feasible trials | Linear force ramp | Two-input fuzzy control | Multi-factor fuzzy control |
|---|---:|---:|---:|---:|
| Steady | 2,409 | 41.80% | 52.30% | 53.13% |
| Load pulse | 1,840 | 46.79% | 49.84% | 65.60% |
| Friction drop | 1,798 | 55.39% | 51.39% | 70.63% |
| Combined | 1,761 | 49.18% | 49.63% | 68.31% |

A successful grasp moved at most 10 mm, stayed at or below 1 mm/s throughout the final 0.5 s, and kept contact force and compression within their limits.

## How to run

From the project root, run the following command with Python 3. The simulation and its outputs use only the standard library.

```sh
python3 grip-control/extended.py --trials-per-strategy 10000
```

Open the interactive report (`report.html`, generated on run) to filter outcomes and inspect the force, slip, compression, load and friction curves. Use the [SVG chart](strategy-success-rates.svg) in slides or use the trial-level CSV (`metrics.csv`, generated on run) for further analysis.
