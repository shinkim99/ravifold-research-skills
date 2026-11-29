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


def audit(data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError(f"Expected schema {SCHEMA}")
    protocol, report = data["protocol"], data["reported"]
    mass = decimal(protocol["active_mass_mg"], "protocol.active_mass_mg", positive=True)
    last = cycle_number(protocol["last_completed_cycle"])
    tolerance = decimal(data.get("absolute_tolerance", "0.01"), "absolute_tolerance")
    source = rows(data["source"], "source")
    calculated = {}
    for number, row in source.items():
        if type(row["complete"]) is not bool:
            raise ValueError(f"Cycle {number}: complete must be true or false")
        if not row["complete"]:
            continue
        charge = decimal(row["charge_mah"], f"Cycle {number} charge_mah", positive=True)
        discharge = decimal(row["discharge_mah"], f"Cycle {number} discharge_mah")
        calculated[number] = {
            "discharge_mah_g": discharge * 1000 / mass,
            "coulombic_efficiency_percent": 100 * discharge / charge,
        }
    if not calculated or max(calculated) != last:
        raise ValueError("Last completed cycle from source does not match the independent record")
    if any(number < last and not row["complete"] for number, row in source.items()):
        raise ValueError("An earlier source cycle is incomplete")
    first = cycle_number(protocol.get("first_completed_cycle", min(calculated)))
    if first > last or len(calculated) != last - first + 1 or min(calculated) != first:
        raise ValueError("Source is missing a cycle in the declared completed range")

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

    baseline_rate, baseline = phase(protocol["baseline"], "protocol.baseline")
    recovery_rate, recovery = phase(protocol["recovery"], "protocol.recovery")
    if baseline_rate != recovery_rate or max(baseline) >= min(recovery):
        raise ValueError("Baseline must precede recovery at the same C-rate")
    if not all(n in calculated for n in baseline + recovery):
        raise ValueError("Baseline and recovery require completed source cycles")
    means = [sum(calculated[n]["discharge_mah_g"] for n in group) / len(group)
             for group in (baseline, recovery)]
    if not means[0]:
        raise ValueError("Baseline discharge capacity must be positive")
    recovery_percent = 100 * means[1] / means[0]
    for key, rate, numbers in (("baseline", baseline_rate, baseline), ("recovery", recovery_rate, recovery)):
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
    args = parser.parse_args()
    try:
        data = json.loads(args.comparison.read_text(encoding="utf-8-sig"),
                          parse_float=Decimal, object_pairs_hook=unique_keys)
        with localcontext() as context:
            context.prec = 28
            result = audit(data)
        code = 0 if result["status"] == "passed" else 1
    except (OSError, ValueError, KeyError, TypeError, DecimalException) as error:
        result, code = {"status": "invalid_input", "error": str(error)}, 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
