"""Run paired robustness trials for an expanded prosthetic grip simulation."""
import argparse
import csv
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
import json
from math import exp
from pathlib import Path
from random import Random
from time import perf_counter

from extended_outputs import write_outputs
from fuzzy_control import ACTUATOR_RATE, GRAVITY, OPTIMIZED_PROFILE, fuzzy_rate

DT = 0.004
DURATION = 5
STEPS = round(DURATION / DT)
HOLD_STEPS = round(0.5 / DT)
TAU = OPTIMIZED_PROFILE.force_time_constant
METHODS = ("linear_ramp", "two_signal", "multi_signal")
FRICTIONS = (0.22, 0.30, 0.42, 0.60)


@dataclass(frozen=True)
class Specimen:
    name: str
    mass: float
    stiffness: float
    nominal: float
    force_limit: float
    compression_limit: float


SPECIMENS = (
    Specimen("Foam block", 0.13, 680, 1.8, 4.2, 0.0055),
    Specimen("Rubber ball", 0.20, 1400, 2.6, 6.1, 0.0040),
    Specimen("Plastic case", 0.28, 4200, 3.3, 7.5, 0.0017),
    Specimen("Weighted cup", 0.36, 2200, 3.9, 8.8, 0.0036),
)
CONDITIONS = ("Steady", "Load pulse", "Friction drop", "Combined")


def clamp(value, low, high):
    return min(high, max(low, value))


@lru_cache(maxsize=8192)
def slip_rule(error_bin, speed_bin):
    # Sample the same Mamdani controller on a grid shared by both fuzzy methods.
    return fuzzy_rate(error_bin * 0.04, speed_bin * 0.001, OPTIMIZED_PROFILE)


def ramp(value, low, high):
    return clamp((value - low) / (high - low), 0.0, 1.0)


def multi_rate(base, velocity, acceleration, load_ratio, compression_ratio):
    """Combine graded slip, shear and deformation rules with the base rule."""
    slipping = ramp(velocity, 0.003, 0.020)
    accelerating = ramp(acceleration, 0.25, 2.0)
    loaded = ramp(load_ratio, 0.30, 0.49)
    urgent = max(min(slipping, accelerating), loaded)
    near_compression_limit = ramp(compression_ratio, 0.88, 0.98)
    # Positive additional grip demand falls as the object approaches its limit.
    return (max(base, 105.0 * urgent) * (1.0 - near_compression_limit)
            - 24.0 * ramp(compression_ratio, 0.96, 1.04))


def environment(specimen, friction, condition, seed):
    rng = Random(seed)
    mu = friction * rng.uniform(0.94, 1.06)
    mass = specimen.mass * rng.uniform(0.95, 1.05)
    stiffness = specimen.stiffness * rng.uniform(0.94, 1.06)
    factor = rng.uniform(0.66, 0.78)
    pulse = mass * GRAVITY * rng.uniform(0.25, 0.48)
    onset = round(rng.uniform(1.15, 1.55) / DT)
    reduced = round(rng.uniform(2.15, 2.55) / DT)
    duration = round(0.36 / DT)
    delay = rng.choice((1, 2, 3))
    drive_gain = 1.0 - exp(-DT / (TAU * rng.uniform(0.8, 1.25)))
    do_pulse = condition in ("Load pulse", "Combined")
    do_reduce = condition in ("Friction drop", "Combined")
    path = []
    for step in range(STEPS):
        load = mass * GRAVITY + (pulse if do_pulse and onset <= step < onset + duration else 0.0)
        current_mu = mu * (factor if do_reduce and step >= reduced else 1.0)
        path.append((load, current_mu, rng.gauss(0, 0.027), rng.gauss(0, 0.0025),
                     rng.gauss(0, 0.045), rng.gauss(0, 0.000028)))
    required = max(load / (2 * current_mu) for load, current_mu, *_ in path)
    feasible = required <= min(specimen.force_limit, stiffness * specimen.compression_limit)
    return mass, stiffness, delay, drive_gain, path, required, feasible


def simulate(specimen, method, env, capture=False):
    mass, stiffness, delay, gain, path, required, feasible = env
    target = force = specimen.nominal
    velocity = travel = filtered_speed = filtered_load = 0.0
    filtered_force = force
    filtered_compression = force / stiffness
    filtered_acceleration = 0.0
    # Each policy sees the same delayed sensor channels and paired noise.
    lagged = [(force, 0.0, 0.0, force / stiffness)] * delay
    final_target = 0.95 * min(specimen.force_limit, specimen.stiffness * specimen.compression_limit)
    history = []
    peak_force = force
    peak_compression = force / stiffness
    force_sum = 0.0
    last_moving = 0
    for step, (load, mu, nf, nv, nl, nc) in enumerate(path):
        slot = step % delay
        delayed_force, delayed_speed, delayed_shear, delayed_compression = lagged[slot]
        filtered_force += .66 * (delayed_force + nf - filtered_force)
        if method == "linear_ramp":
            elapsed = (step + 1) * DT
            target = specimen.nominal + (final_target - specimen.nominal) * elapsed / DURATION
        else:
            previous = filtered_speed
            filtered_speed += .62 * (max(0.0, delayed_speed + nv) - filtered_speed)
            rate = slip_rule(round(clamp(target - filtered_force, -4, 4) / .04),
                             round(clamp(filtered_speed - .004, 0, .375) / .001))
            if method == "multi_signal":
                filtered_acceleration += .30 * ((filtered_speed - previous) / DT - filtered_acceleration)
                filtered_load += .58 * (max(0.0, delayed_shear + nl) - filtered_load)
                filtered_compression += .35 * (delayed_compression + nc - filtered_compression)
                rate = multi_rate(rate, filtered_speed, filtered_acceleration,
                                  filtered_load / max(0.4, 2 * filtered_force),
                                  filtered_compression / specimen.compression_limit)
            target = clamp(target + DT * rate, 0.0, specimen.force_limit)
        new_force = clamp(force + clamp(gain * (target - filtered_force),
                                        -ACTUATOR_RATE * DT, ACTUATOR_RATE * DT),
                          0, specimen.force_limit)
        shear_capacity = mu * (force + new_force)
        shear = shear_capacity if velocity > 0 else min(shear_capacity, load)
        acceleration = (load - shear_capacity) / mass
        travel_time = min(DT, -velocity / acceleration) if acceleration < 0 else DT
        travel += velocity * travel_time + 0.5 * acceleration * travel_time ** 2
        velocity = max(0.0, velocity + acceleration * DT)
        force = new_force
        compression = force / stiffness
        lagged[slot] = (force, velocity, shear, compression)
        peak_force = max(peak_force, force)
        peak_compression = max(peak_compression, compression)
        if velocity > .001:
            last_moving = step + 1
        if step >= STEPS - HOLD_STEPS:
            force_sum += force
        dropped = travel >= .03
        if capture and (step % 5 == 0 or dropped or step == STEPS - 1):
            history.append([round((step+1)*DT, 4), round(force, 4), round(travel*1000, 4),
                            round(compression*1000, 4), round(load, 4), round(mu, 4), round(velocity*1000, 4)])
        if dropped:
            break
    stable = not dropped and last_moving <= STEPS - HOLD_STEPS
    compression_exceeded = peak_compression > specimen.compression_limit
    return dict(feasible=feasible, success=stable and travel <= .01 and not compression_exceeded,
                dropped=dropped, compression_exceeded=compression_exceeded,
                required_force_N=required, slip_mm=travel*1000, peak_force_N=peak_force,
                peak_compression_mm=peak_compression*1000,
                stable_mean_force_N=force_sum/HOLD_STEPS if stable else None), history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    counts = parser.add_mutually_exclusive_group()
    counts.add_argument("--repeats", type=int, help="Random replicates per case")
    counts.add_argument("--trials-per-strategy", type=int, help="Total paired scenarios (default: 10000)")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "extended-results")
    args = parser.parse_args()
    cases = list(product(range(len(SPECIMENS)), range(len(FRICTIONS)), range(len(CONDITIONS))))
    case_count = len(cases)
    if args.repeats is not None and args.repeats < 1:
        parser.error("--repeats must be positive")
    trials = args.trials_per_strategy
    if trials is None:
        trials = args.repeats * case_count if args.repeats is not None else 10_000
    if not case_count <= trials <= 100_000 * case_count:
        parser.error(f"Use between {case_count} and {100_000 * case_count} trials per strategy")
    base_count, extra_count = divmod(trials, case_count)
    # For 10,000 trials, the first 16 cases balance extras across all three factors.
    extra_cases = set(sorted(cases, key=lambda case: (sum(case) % len(CONDITIONS), case))[:extra_count])
    start = perf_counter()
    rows, examples = [], []
    for specimen_id, specimen in enumerate(SPECIMENS):
        for friction_id, friction in enumerate(FRICTIONS):
            for condition_id, condition in enumerate(CONDITIONS):
                case_id = 16*specimen_id + 4*friction_id + condition_id
                sample = dict(object=specimen.name, friction=friction, condition=condition,
                              force_limit=specimen.force_limit, compression_limit=specimen.compression_limit*1000,
                              traces={})
                case_key = (specimen_id, friction_id, condition_id)
                for replicate in range(base_count + (case_key in extra_cases)):
                    seed = 12467 + 100000*case_id + replicate
                    env = environment(specimen, friction, condition, seed)
                    for method in METHODS:
                        result, trace = simulate(specimen, method, env, replicate == 0)
                        rows.append(dict(object=specimen.name, friction=friction, condition=condition,
                                         replicate=replicate+1, seed=seed, method=method, **result))
                        if trace:
                            sample["traces"][method] = dict(points=trace, result=result)
                examples.append(sample)
        print(f"Finished {specimen.name}: {len(rows):,} runs in {perf_counter()-start:.1f} s", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "metrics.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = []
    for condition in (None, *CONDITIONS):
        for method in METHODS:
            group = [row for row in rows if row["method"] == method
                     and (condition is None or row["condition"] == condition)]
            feasible = [row for row in group if row["feasible"]]
            summary.append(dict(condition=condition or "All", method=method, total=len(group),
                                feasible=len(feasible), success=sum(r["success"] for r in feasible),
                                dropped=sum(r["dropped"] for r in feasible),
                                compressed=sum(r["compression_exceeded"] for r in feasible)))
    runtime = round(perf_counter()-start, 2)
    payload = dict(runtime=runtime, runs=len(rows), trials_per_strategy=trials,
                   min_repeats=base_count, max_repeats=base_count + bool(extra_count),
                   summary=summary, examples=examples)
    template = Path(__file__).with_name("extended_report.html").read_text(encoding="utf-8")
    (args.output / "report.html").write_text(template.replace("__DATA__", json.dumps(payload)), encoding="utf-8")
    write_outputs(args.output, summary, trials, len(rows), runtime)
    print(f"{len(rows):,} runs in {runtime:.2f} s. Results: {args.output}")
    print(f"Open {args.output / 'report.html'} or {args.output / 'results.md'}")
    print([row for row in summary if row["condition"] == "All"])


if __name__ == "__main__":
    main()
