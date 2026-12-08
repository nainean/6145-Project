# Prosthetic Grip Force Control

This project compares a linear force ramp, two-input Mamdani fuzzy control, and multi-factor fuzzy control in a simulated two-finger prosthetic gripper.

## Run the simulation

From the repository root, run:

```sh
python3 grip-control/extended.py
```

The simulation uses only the Python 3 standard library. By default, each strategy runs on the same 10,000 paired trials. For a quick preview with 128 trials per strategy:

```sh
python3 grip-control/extended.py --repeats 2 --output preview-results
```

## View the results

The full run creates the following files in `grip-control/extended-results/`. The preview writes the same files to `preview-results/`.

| File | Contents |
| --- | --- |
| `report.ipynb` | Five-input controller explorer, active Mamdani rules, and the saved success-rate chart. |
| `results.md` | Run summary and performance by condition. |
| `strategy-success-rates.svg` | Horizontal bar chart for presentations. |
| `metrics.csv` | Trial-level data. |

Open `report.ipynb` in JupyterLab or VS Code with a Python notebook kernel. The chart is saved in the notebook. Use **Run All** to activate the sliders. If the interface blocks the interactive output, trust the notebook you generated locally.

You can also open [the demo notebook](grip-control/grip-control-demo.ipynb) directly. With no saved trial data, it runs a small preview to populate the chart.

Success rates use common statically feasible trials and require meeting the slip, stability, force, and compression limits.
