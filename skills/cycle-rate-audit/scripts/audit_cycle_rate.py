"""Independently audit normalized battery cycle and rate-capability results."""

import argparse
from decimal import Decimal, DecimalException, localcontext
import json
from pathlib import Path
import sys


SCHEMA = "cycle-rate-audit/1"


def decimal(value, label, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{label} must be a decimal number")
    number = Decimal(value)
    if not number.is_finite() or number < 0 or positive and not number:
        raise ValueError(f"{label} must be finite and {'positive' if positive else 'nonnegative'}")
    return number


def cycle_number(value):
    if type(value) is not int or value < 1:
        raise ValueError("Cycle numbers must be positive integers")
    return value


def rows(items, label):
    if not isinstance(items, list) or not items:
        raise ValueError(f"{label} must be a nonempty list of cycle records")
    result = {}
    for item in items:
        number = cycle_number(item["cycle"])
        if number in result:
            raise ValueError(f"Duplicate cycle {number} in {label}")
        result[number] = item
    return result


def phase(record, label):
    rate = decimal(record["rate_c"], label + ".rate_c", positive=True)
    cycles = record["cycles"]
    if not isinstance(cycles, list) or not cycles:
        raise ValueError(f"{label}.cycles must name the included cycles")
    numbers = [cycle_number(n) for n in cycles]
    if len(numbers) != len(set(numbers)):
        raise ValueError(f"{label}.cycles contains duplicates")
    return rate, numbers


def completed_rows(protocol, source):
    last = cycle_number(protocol["last_completed_cycle"])
    completed = {}
    for number, row in source.items():
        if type(row["complete"]) is not bool:
            raise ValueError(f"Cycle {number}: complete must be true or false")
        if row["complete"]:
            completed[number] = row
    if not completed or max(completed) != last:
        raise ValueError("Last completed cycle from source does not match the independent record")
    if any(number < last and not row["complete"] for number, row in source.items()):
        raise ValueError("An earlier source cycle is incomplete")
    first = cycle_number(protocol.get("first_completed_cycle", min(completed)))
    if first > last or len(completed) != last - first + 1 or min(completed) != first:
        raise ValueError("Source is missing a cycle in the declared completed range")
    return completed


def phase_means(baseline, recovery, capacities):
    if baseline[0] != recovery[0] or max(baseline[1]) >= min(recovery[1]):
        raise ValueError("Baseline must precede recovery at the same C-rate")
    means = []
    for _, group in (baseline, recovery):
        if not all(n in capacities for n in group):
            raise ValueError("Baseline and recovery require completed source cycles")
        means.append(sum(capacities[n] for n in group) / len(group))
    if not means[0]:
        raise ValueError("Baseline discharge capacity must be positive")
    return means


def audit(data, *, calculate_recovery=False):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError(f"Expected schema {SCHEMA}")
    protocol = data["protocol"]
    completed = completed_rows(protocol, rows(data["source"], "source"))
    last = max(completed)
    baseline = phase(protocol["baseline"], "protocol.baseline")
    recovery = phase(protocol["recovery"], "protocol.recovery")
    discharge = {n: decimal(row["discharge_mah"], f"Cycle {n} discharge_mah")
                 for n, row in completed.items()}
    if calculate_recovery:
        base_mean, return_mean = phase_means(baseline, recovery, discharge)
        for rate, group in (baseline, recovery):
            for n in group:
                if "discharge_rate_c" in completed[n]:
                    measured = decimal(completed[n]["discharge_rate_c"], f"Cycle {n} discharge_rate_c", positive=True)
                    if measured != rate:
                        raise ValueError(f"Cycle {n}: source discharge_rate_c differs from the protocol")
        return {
            "status": "calculated", "scope": "recovery_only", "last_completed_cycle": last,
            "rate_c": str(baseline[0]), "baseline_cycles": baseline[1], "recovery_cycles": recovery[1],
            "baseline_discharge_mah": str(base_mean), "recovery_discharge_mah": str(return_mean),
            "recovery_percent": str(100 * return_mean / base_mean),
        }

    mass = decimal(protocol["active_mass_mg"], "protocol.active_mass_mg", positive=True)
    report = data["reported"]
    tolerance = decimal(data.get("absolute_tolerance", "0.01"), "absolute_tolerance")
    calculated = {}
    for n, row in completed.items():
        charge = decimal(row["charge_mah"], f"Cycle {n} charge_mah", positive=True)
        calculated[n] = {"discharge_mah_g": discharge[n] * 1000 / mass,
                         "coulombic_efficiency_percent": 100 * discharge[n] / charge}

    reported = rows(report["cycles"], "reported.cycles")
    issues = []

    def compare(field, expected, observed, limit=Decimal(0)):
        if isinstance(expected, Decimal):
            observed = decimal(observed, field)
            same = abs(expected - observed) <= limit
        else:
            same = expected == observed
        if not same:
            display = lambda v: str(v) if isinstance(v, Decimal) else v
            issues.append({"field": field, "expected": display(expected), "observed": display(observed)})

    compare("reported.active_mass_mg", mass, report["active_mass_mg"])
    compare("reported.last_completed_cycle", last, cycle_number(report["last_completed_cycle"]))
    compare("reported.cycle_numbers", sorted(calculated), sorted(reported))
    for number in sorted(calculated.keys() & reported.keys()):
        for field, expected in calculated[number].items():
            compare(f"cycle[{number}].{field}", expected, reported[number][field], tolerance)

    means = phase_means(baseline, recovery, {n: row["discharge_mah_g"] for n, row in calculated.items()})
    recovery_percent = 100 * means[1] / means[0]
    for key, (rate, numbers) in (("baseline", baseline), ("recovery", recovery)):
        reported_rate, reported_cycles = phase(report[key], "reported." + key)
        compare(f"reported.{key}.rate_c", rate, reported_rate)
        compare(f"reported.{key}.cycles", sorted(numbers), sorted(reported_cycles))
    compare("reported.recovery_percent", recovery_percent, report["recovery_percent"], tolerance)
    return {
        "status": "mismatch" if issues else "passed",
        "completed_cycles": len(calculated),
        "last_completed_cycle": last,
        "baseline_discharge_mah_g": str(means[0]),
        "recovery_discharge_mah_g": str(means[1]),
        "recovery_percent": str(recovery_percent),
        "issues": issues,
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate input field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", type=Path)
    parser.add_argument("--calculate-recovery", action="store_true",
                        help="Calculate same-cell recovery from discharge mAh without mass or a reported value")
    args = parser.parse_args()
    try:
        data = json.loads(args.comparison.read_text(encoding="utf-8-sig"),
                          parse_float=Decimal, object_pairs_hook=unique_keys)
        with localcontext() as context:
            context.prec = 28
            result = audit(data, calculate_recovery=args.calculate_recovery)
        code = 1 if result["status"] == "mismatch" else 0
    except (OSError, ValueError, KeyError, TypeError, DecimalException) as error:
        result, code = {"status": "invalid_input", "error": str(error)}, 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
