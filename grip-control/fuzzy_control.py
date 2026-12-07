"""Mamdani inference used by the paired grasp simulations."""
from dataclasses import dataclass

GRAVITY = 9.81
ACTUATOR_RATE = 70.0  # N per finger per second
SPEED_TOLERANCE = 0.001


@dataclass(frozen=True)
class Profile:
    force_time_constant: float
    slip_gain: float
    output_gain: float



OPTIMIZED_PROFILE = Profile(0.008, 2.0, 3.5)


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
