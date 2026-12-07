"""Reproduce the six prosthetic grip scenarios and generate the offline report."""
import argparse
import csv
import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path

DT = 0.002
DURATION = 5.0
GRAVITY = 9.81
ACTUATOR_RATE = 70.0  # N per finger per second
SPEED_TOLERANCE = 0.001
SLIP_LIMIT = 0.010
DROP_DISTANCE = 0.030
TAIL = 0.5

METHODS = ("fuzzy", "fixed_nominal", "fixed_high")
FRICTION = (0.60, 0.35, 0.18)


@dataclass(frozen=True)
class Object:
    name: str
    mass: float
    stiffness: float
    initial_force: float
    limit: float


@dataclass(frozen=True)
class Profile:
    force_time_constant: float
    slip_gain: float
    output_gain: float


PROFILES = {
    "original": Profile(0.020, 1.0, 1.0),
    "optimized": Profile(0.008, 2.0, 3.5),
}


OBJECTS = (Object("A", 0.15, 800, 1.8, 4.5), Object("B", 0.25, 3000, 3.0, 6.5))

# Trapezoids (a, b, c, d). Setting b = c gives a triangle.
ERROR = ((-4, -4, -0.85, -0.15), (-0.85, 0, 0, 0.85), (0.15, 0.85, 4, 4))
SPEED = ((0, 0, SPEED_TOLERANCE, 0.012), (0.001, 0.025, 0.025, 0.09), (0.025, 0.09, 0.75, 0.75))
OUTPUT = ((-12, 0, 0, 12), (8, 32, 32, 56), (38, 78, 78, 118))
RULES = ((0, 0, 1), (0, 1, 2), (0, 1, 1))  # Error rows: above, near, below
OUTPUT_GRID = tuple(range(-12, 119))


def trapezoid(value, points):
    a, b, c, d = points
    if value < a or value > d:
        return 0.0
    if b <= value <= c:
        return 1.0
    if value < b:
        return (value - a) / (b - a)
    return (d - value) / (d - c)


OUTPUT_SAMPLES = tuple(tuple(trapezoid(rate, shape) for shape in OUTPUT) for rate in OUTPUT_GRID)


def fuzzy_rate(error, speed, profile):
    error = min(4, max(-4, error))
    speed = min(0.75, max(0, speed * profile.slip_gain))
    error_membership = [trapezoid(error, shape) for shape in ERROR]
    speed_membership = [trapezoid(speed, shape) for shape in SPEED]
    heights = [0.0, 0.0, 0.0]
    for row, error_degree in enumerate(error_membership):
        for column, speed_degree in enumerate(speed_membership):
            outcome = RULES[row][column]
            heights[outcome] = max(heights[outcome], min(error_degree, speed_degree))
    if not any(heights[1:]):
        return 0.0  # Only the symmetric "hold" output is active.
    weighted_sum = area = 0.0
    for rate, degrees in zip(OUTPUT_GRID, OUTPUT_SAMPLES):
        degree = max(min(height, membership) for height, membership in zip(heights, degrees))
        weighted_sum += rate * degree
        area += degree
    return profile.output_gain * max(0.0, weighted_sum / area)


def advance_slip(obj, friction, force, speed, displacement, dt):
    acceleration = GRAVITY - 2 * friction * force / obj.mass
    # When kinetic friction brings velocity to zero, static friction can hold.
    travel_time = min(dt, -speed / acceleration) if acceleration < 0 else dt
    displacement += speed * travel_time + 0.5 * acceleration * travel_time ** 2
    return max(0.0, speed + acceleration * dt), displacement


def simulate(obj, friction, method, dt, profile):
    force = target = obj.initial_force
    speed = travel = 0.0
    rows = [(0.0, force, target, speed, travel, force / obj.stiffness)]
    for step in range(1, round(DURATION / dt) + 1):
        if method == "fuzzy":
            target += dt * fuzzy_rate(target - force, speed, profile)
        elif method == "fixed_high":
            target = 0.95 * obj.limit
        target = min(target, obj.limit)
        force_rate = (target - force) / profile.force_time_constant
        next_force = force + dt * min(ACTUATOR_RATE, max(-ACTUATOR_RATE, force_rate))
        speed, travel = advance_slip(obj, friction, (force + next_force) / 2, speed, travel, dt)
        force = next_force
        rows.append((step * dt, force, target, speed, travel, force / obj.stiffness))
        if travel >= DROP_DISTANCE:
            break
    return rows


def summarize(obj, friction, method, rows):
    dt = rows[1][0]
    end_time, _, _, _, travel, _ = rows[-1]
    required_force = obj.mass * GRAVITY / (2 * friction)
    dropped = travel >= DROP_DISTANCE
    peak_force = max(row[1] for row in rows)
    tail = [row for row in rows if row[0] >= end_time - TAIL - 1e-10]
    stable = not dropped and end_time >= DURATION - 1e-10 and all(row[3] <= SPEED_TOLERANCE for row in tail)
    settling_time = None
    mean_force = None
    if stable:
        last_moving = max((i for i, row in enumerate(rows) if row[3] > SPEED_TOLERANCE), default=-1)
        settling_time = rows[last_moving + 1][0]
        mean_force = sum(row[1] for row in tail) / len(tail)
    return dict(
        object=obj.name, friction=friction, method=method,
        feasible=required_force <= obj.limit, required_force_N=required_force,
        force_limit_N=obj.limit, success=stable and travel <= SLIP_LIMIT and peak_force <= obj.limit,
        dropped=dropped, end_time_s=end_time, max_slip_mm=travel * 1000,
        peak_force_N=peak_force, limit_command_reached=any(row[2] >= obj.limit for row in rows),
        over_limit_s=sum(row[1] > obj.limit for row in rows) * dt,
        settling_time_s=settling_time, stable_mean_force_N=mean_force,
        peak_compression_mm=max(row[5] for row in rows) * 1000,
    )


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results"))
    parser.add_argument("--dt", type=float, default=DT, help="Time step in seconds")
    parser.add_argument("--profile", choices=PROFILES, default="optimized")
    args = parser.parse_args()
    profile = PROFILES[args.profile]
    if not 0 < args.dt <= 0.01 or abs(round(DURATION / args.dt) * args.dt - DURATION) > 1e-10:
        parser.error("Choose a positive step of at most 0.01 s that divides 5 s exactly.")
    args.output.mkdir(parents=True, exist_ok=True)
    results, traces, series = [], [], []
    for obj, friction, method in product(OBJECTS, FRICTION, METHODS):
        rows = simulate(obj, friction, method, args.dt, profile)
        result = summarize(obj, friction, method, rows)
        results.append(result)
        traces.extend((obj.name, friction, method, *row) for row in rows)
        stride = max(1, round(0.01 / args.dt))
        sampled = rows[:-1:stride] + [rows[-1]]
        series.append(dict(result=result, points=[[round(value, 7) for value in row] for row in sampled]))
    write_csv(args.output / "metrics.csv", results[0].keys(), (row.values() for row in results))
    write_csv(args.output / "timeseries.csv",
              ("object", "friction", "method", "time_s", "force_N", "target_N", "speed_m_s", "slip_m", "compression_m"),
              traces)
    template = Path(__file__).with_name("report_template.html").read_text(encoding="utf-8")
    payload = dict(
        series=series, error=ERROR, rules=RULES,
        speed=[[point / profile.slip_gain for point in shape] for shape in SPEED],
        output=[[point * profile.output_gain for point in shape] for shape in OUTPUT],
        profile=args.profile, force_time_constant_ms=1000 * profile.force_time_constant,
    )
    (args.output / "report.html").write_text(template.replace("__SIMULATION_DATA__", json.dumps(payload)), encoding="utf-8")
    for method in METHODS:
        chosen = [row for row in results if row["method"] == method and row["feasible"]]
        print(f"{method}: {sum(row['success'] for row in chosen)}/{len(chosen)} feasible grasps succeeded")


if __name__ == "__main__":
    main()
