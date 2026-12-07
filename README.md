# Prosthetic Grip Force Control

This biomedical engineering project compares three grip force strategies in a simulated two-finger prosthetic gripper: a linear force ramp, two-input Mamdani fuzzy control, and multi-factor fuzzy control. The simulation evaluates grasp stability and object compression under steady conditions, load pulses, friction drops, and combined disturbances.

## Run

Use Python 3. No third-party packages are required. From the repository root:

```sh
python3 grip-control/extended.py
```

The default experiment runs each strategy on the same 10,000 paired scenarios. For a quick preview with 128 scenarios per strategy:

```sh
python3 grip-control/extended.py --repeats 2 --output preview-results
```

## Outputs

Full-run files are written to `grip-control/extended-results/`. Preview files are written to `preview-results/`.

| File | Contents |
| --- | --- |
| `report.html` | Interactive charts for comparing grasp outcomes, force, slip, and compression. Open it in a browser. |
| `results.md` | Success rates and a breakdown by experimental condition. |
| `strategy-success-rates.svg` | Overall success-rate chart for the three strategies. |
| `metrics.csv` | Results for each controller run. |

Success rates use the statically feasible trials shared by all three strategies. A successful grasp meets the slip, stability, force, and compression criteria.
