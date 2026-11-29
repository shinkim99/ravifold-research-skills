import copy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills/cycle-rate-audit"


class CycleRateAuditTests(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((ROOT / "references/sample.json").read_text(encoding="utf-8"))

    def audit(self, data, *options):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/audit_cycle_rate.py"), str(path), *options],
                                 capture_output=True, text=True)
        return run.returncode, json.loads(run.stdout)

    def test_reference_case_and_unfinished_tail(self):
        code, result = self.audit(self.sample)
        self.assertEqual(code, 0)
        self.assertEqual(result["last_completed_cycle"], 5)
        self.assertEqual(Decimal(result["recovery_percent"]), Decimal(18000) / Decimal(185))

    def test_report_hides_last_completed_cycle(self):
        self.sample["reported"]["cycles"].pop()
        self.sample["reported"]["last_completed_cycle"] = 4
        code, result = self.audit(self.sample)
        self.assertEqual(code, 1)
        self.assertEqual([i["field"] for i in result["issues"]],
                         ["reported.last_completed_cycle", "reported.cycle_numbers"])

    def test_report_uses_wrong_c_rate_and_baseline(self):
        self.sample["reported"]["baseline"] = {"rate_c": "1", "cycles": [3]}
        self.sample["reported"]["recovery_percent"] = "120"
        code, result = self.audit(self.sample)
        self.assertEqual(code, 1)
        self.assertEqual([i["field"] for i in result["issues"]],
                         ["reported.baseline.rate_c", "reported.baseline.cycles", "reported.recovery_percent"])

    def test_report_wrong_mass_and_swapped_capacity(self):
        self.sample["reported"]["active_mass_mg"] = "50"
        self.sample["reported"]["cycles"][0]["discharge_mah_g"] = "200"
        self.sample["reported"]["cycles"][0]["coulombic_efficiency_percent"] = "111.11"
        code, result = self.audit(self.sample)
        self.assertEqual(code, 1)
        self.assertEqual(len(result["issues"]), 3)

    def test_source_cannot_prove_declared_end_or_intermediate_cycle(self):
        for removed in (2, 4):
            with self.subTest(removed=removed):
                data = copy.deepcopy(self.sample)
                data["source"].pop(removed)
                self.assertEqual(self.audit(data)[0], 2)

    def test_protocol_requires_comparable_rate(self):
        self.sample["protocol"]["recovery"]["rate_c"] = "0.2"
        code, result = self.audit(self.sample)
        self.assertEqual(code, 2)
        self.assertIn("same C-rate", result["error"])

    def test_signed_input_requires_explicit_normalization(self):
        self.sample["source"][0]["discharge_mah"] = "-0.9"
        self.assertEqual(self.audit(self.sample)[0], 2)

    def test_recovery_only_uses_absolute_discharge_and_reports_scope(self):
        self.sample["protocol"].pop("active_mass_mg")
        self.sample.pop("reported")
        for row in self.sample["source"]:
            row.pop("charge_mah", None)
        self.assertEqual(self.audit(self.sample)[0], 2)
        code, result = self.audit(self.sample, "--calculate-recovery")
        self.assertEqual((code, result["status"], result["scope"]), (0, "calculated", "recovery_only"))
        self.assertEqual(Decimal(result["baseline_discharge_mah"]), Decimal("0.925"))
        self.assertEqual(Decimal(result["recovery_percent"]), Decimal(18000) / 185)
        self.assertEqual(result["recovery_cycles"], [4, 5])

    def test_recovery_only_checks_rate_completion_and_denominator(self):
        for fault in ("rate", "incomplete", "zero"):
            with self.subTest(fault=fault):
                data = copy.deepcopy(self.sample)
                if fault == "rate":
                    data["source"][3]["discharge_rate_c"] = "1"
                elif fault == "incomplete":
                    data["protocol"]["recovery"]["cycles"] = [6]
                else:
                    for row in data["source"][:2]:
                        row["discharge_mah"] = "0"
                self.assertEqual(self.audit(data, "--calculate-recovery")[0], 2)
