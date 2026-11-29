"""Bracket a declared conductivity crossover by direction and specimen."""

import argparse
from collections import defaultdict
from decimal import Decimal, DecimalException
import json
from pathlib import Path
import sys


SCHEMA = "cnt-percolation-audit/1"
DIRECTIONS = {"in_plane", "through_plane"}


def number(value, field, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} must be a number")
    result = Decimal(value)
    if not result.is_finite() or result < 0 or positive and not result:
        raise ValueError(f"{field} must be finite and {'positive' if positive else 'nonnegative'}")
    return result


def measurement(row, threshold):
    quantified = "conductivity_s_m" in row
    censored = "below_detection_s_m" in row
    if quantified == censored:
        raise ValueError("Provide one of conductivity_s_m and below_detection_s_m")
    if quantified:
        value = number(row["conductivity_s_m"], "conductivity_s_m")
        return "above" if value >= threshold else "below"
    upper = number(row["below_detection_s_m"], "below_detection_s_m", positive=True)
    return "below" if upper <= threshold else "unresolved"


def level_state(states, minimum):
    if len(states) < minimum:
        return "insufficient_replicates"
    unique = set(states)
    if unique == {"below"}:
        return "confirmed_below"
    if unique == {"above"}:
        return "confirmed_above"
    if {"above", "below"} <= unique:
        return "mixed"
    return "unresolved"


def bracket(groups, minimum):
    levels = [(loading, len(states), level_state(states, minimum))
              for loading, states in sorted(groups.items())]
    lower = [loading for loading, _, state in levels if state == "confirmed_below"]
    upper = [loading for loading, _, state in levels if state == "confirmed_above"]
    bounds = None
    if lower and upper:
        if max(lower) >= min(upper):
            status = "reversal_observed"
        else:
            status = "bracketed"
            bounds = {"below_percent": str(max(lower)), "at_or_above_percent": str(min(upper))}
    elif lower:
        status = "no_confirmed_above"
    elif upper:
        status = "no_confirmed_below"
    else:
        status = "no_confirmed_levels"
    return {"status": status, "observed_bracket": bounds,
            "levels": [{"loading_percent": str(loading), "specimens": count, "state": state}
                       for loading, count, state in levels]}


def audit(data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError(f"Expected schema {SCHEMA}")
    basis = data["loading_basis"]
    if basis not in ("wt_percent", "vol_percent"):
        raise ValueError("Declare one loading basis: wt_percent or vol_percent")
    minimum = data.get("minimum_independent_specimens", 2)
    if type(minimum) is not int or minimum < 2:
        raise ValueError("minimum_independent_specimens must be an integer of at least 2")
    threshold = number(data["conductivity_criterion_s_m"], "conductivity_criterion_s_m", positive=True)
    records = data["measurements"]
    if not isinstance(records, list) or not records:
        raise ValueError("measurements must be a nonempty list")
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    for row in records:
        direction = row["direction"]
        if direction not in DIRECTIONS:
            raise ValueError("Declare in_plane or through_plane for every measurement")
        loading = number(row["loading_percent"], "loading_percent")
        if loading > 100:
            raise ValueError("loading_percent cannot exceed 100")
        specimen = row["specimen_id"]
        if not isinstance(specimen, str) or not specimen.strip():
            raise ValueError("Every measurement needs an independent specimen_id")
        key = (direction, specimen.strip())
        if key in seen:
            raise ValueError("Repeated specimen_id inside one direction; reconcile repeats first")
        seen.add(key)
        groups[direction][loading].append(measurement(row, threshold))
    findings = {direction: bracket(levels, minimum) for direction, levels in sorted(groups.items())}
    passed = all(result["status"] == "bracketed" for result in findings.values())
    return {"status": "bracketed" if passed else "inconclusive", "loading_basis": basis,
            "conductivity_criterion_s_m": str(threshold), "directions": findings}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate input field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.measurements.read_text(encoding="utf-8-sig"),
                          parse_float=Decimal, object_pairs_hook=unique_keys)
        result = audit(data)
        code = 0 if result["status"] == "bracketed" else 1
    except (OSError, ValueError, KeyError, TypeError, DecimalException) as error:
        result, code = {"status": "invalid_input", "error": str(error)}, 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
