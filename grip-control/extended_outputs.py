"""Create stand-alone figures and a Markdown summary for one simulation run."""
from html import escape
import json
from pathlib import Path

METHOD_LABELS = {
    "linear_ramp": "Linear force ramp",
    "two_signal": "Two-input fuzzy control",
    "multi_signal": "Multi-factor fuzzy control",
}


def percentage(row):
    return f"{100 * row['success'] / row['feasible']:.2f}%" if row["feasible"] else "N/A"


def success_rate_svg(overall, trials):
    width, height = 1120, 525
    left, right = 340, 1020
    top, bottom = 120, 385
    blue, ink, muted, axis = "#2863A6", "#14283A", "#485E6C", "#364D60"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Successful grasps by strategy</title>',
        '<desc id="desc">' + "; ".join(
            f"{METHOD_LABELS[row['method']]}: {percentage(row)}" for row in overall
        ) + '.</desc>',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, value, size, color=ink, align="start"):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                     f'text-anchor="{align}">{escape(value)}</text>')

    def line(x1, y1, x2, y2, color, stroke=1):
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                     f'stroke="{color}" stroke-width="{stroke}"/>')

    text(55, 65, "Successful grasps by strategy", 35)
    for mark in range(0, 101, 20):
        x = left + (right - left) * mark / 100
        line(x, top, x, bottom, "#DFE7EB")
        line(x, bottom, x, bottom + 5, axis)
        text(x, bottom + 23, f"{mark}%", 15, muted, "middle")
    for i, row in enumerate(overall):
        y = top + (i + 0.5) * (bottom - top) / len(overall)
        text(55, y + 7, METHOD_LABELS[row["method"]], 22)
        ratio = row["success"] / row["feasible"] if row["feasible"] else 0
        size = (right - left) * ratio
        if size:
            parts.append(f'<rect x="{left}" y="{y-22}" width="{size:.2f}" height="44" fill="{blue}"/>')
        label = percentage(row)
        if size > right - left - 90:
            text(left + size - 9, y + 7, label, 22, "white", "end")
        else:
            text(left + size + 13, y + 7, label, 22, blue)
    line(left, bottom, right, bottom, axis, 1.4)
    line(left, top, left, bottom, axis, 1.4)
    text((left + right) / 2, 431, "Success rate (%)", 15, muted, "middle")
    feasible = overall[0]["feasible"]
    text(55, 469, f"Each strategy ran on the same {trials:,} trials. Success rates use the same "
        f"{feasible:,} statically feasible trials.", 15, muted)
    text(55, 494, "Successful grasps met the slip, stability, force and compression limits.", 15, muted)
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"


def write_notebook(folder, config, chart, trials, feasible):
    template = Path(__file__).with_name("grip-control-demo.ipynb")
    notebook = json.loads(template.read_text(encoding="utf-8"))
    cells = {cell["id"]: cell for cell in notebook["cells"]}
    cells["grip-01"]["source"] = [
        "# Prosthetic grip control simulation report\n\n",
        f"This run evaluated each strategy on **{trials:,} paired trials**, "
        f"of which **{feasible:,}** were statically feasible.\n\n",
        "The result chart is saved below. Open this report in JupyterLab or VS Code "
        "and use **Run All** for the five-input slider demo. This notebook does not "
        "need the CSV or the project source files to display its results.",
    ]
    config_data = json.dumps(config)
    cells["grip-02"]["source"] = [
        "import json\n",
        f"config = json.loads({config_data!r})",
    ]
    cells["grip-05"]["source"] = [
        "## 2. Overall grasp success rates\n\n",
        "The chart compares the three strategies on the same statically feasible trials.",
    ]
    figure = cells["grip-06"]
    figure["source"] = ["from IPython.display import SVG, display\n", f"display(SVG(data={chart!r}))"]
    figure["outputs"] = [
        {"output_type": "display_data", "metadata": {}, "data": {"image/svg+xml": chart}}
    ]
    cells["grip-07"]["source"] = [
        "## 3. Reproduce this run\n\n",
        "Use Python 3 from the repository root.\n\n",
        "```sh\n",
        f"python3 grip-control/extended.py --trials-per-strategy {trials}\n",
        "```",
    ]
    (folder / "report.ipynb").write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n",
                                           encoding="utf-8")


def write_outputs(folder, summary, trials, runs, runtime, config):
    overall = [row for row in summary if row["condition"] == "All"]
    chart = success_rate_svg(overall, trials)
    (folder / "strategy-success-rates.svg").write_text(chart, encoding="utf-8")
    write_notebook(folder, config, chart, trials, overall[0]["feasible"])

    lines = [
        "# Grip control simulation results",
        "",
        f"The three strategies each ran on **{trials:,} paired trials** ({runs:,} controller runs). "
        f"Each success rate uses the same **{overall[0]['feasible']:,} statically feasible trials**. "
        f"Simulation and CSV writing took **{runtime:.2f} s** on the machine that ran this experiment.",
        "",
        "![Overall grasp success rates for the three strategies](strategy-success-rates.svg)",
        "",
        "| Strategy | Feasible trials | Successful grasps | Success rate | Drops | Compression violations |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in overall:
        lines.append(
            f"| {METHOD_LABELS[row['method']]} | {row['feasible']:,} | {row['success']:,} | "
            f"{percentage(row)} | {row['dropped']:,} | {row['compressed']:,} |"
        )

    lines += [
        "",
        "## Performance by condition",
        "",
        "| Condition | Feasible trials | " + " | ".join(METHOD_LABELS.values()) + " |",
        "|---|---:|---:|---:|---:|",
    ]
    conditions = dict.fromkeys(row["condition"] for row in summary if row["condition"] != "All")
    for condition in conditions:
        rows = {row["method"]: row for row in summary if row["condition"] == condition}
        feasible = next(iter(rows.values()))["feasible"]
        lines.append(f"| {condition} | {feasible:,} | " +
                     " | ".join(percentage(rows[method]) for method in METHOD_LABELS) + " |")

    lines += [
        "",
        "A successful grasp moved at most 10 mm, stayed at or below 1 mm/s throughout the final 0.5 s, "
        "and kept contact force and compression within their limits.",
        "",
        "## How to run",
        "",
        "From the project root, run the following command with Python 3. "
        "The simulation and its outputs use only the standard library.",
        "",
        "```sh",
        f"python3 grip-control/extended.py --trials-per-strategy {trials}",
        "```",
        "",
        "Open [the result notebook](report.ipynb) for the five-input slider demo and comparison chart. "
        "Use the [SVG chart](strategy-success-rates.svg) in slides "
        "or use the [trial-level CSV](metrics.csv) for further analysis.",
    ]
    (folder / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
