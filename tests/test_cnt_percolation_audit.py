import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills/cnt-percolation-audit"


class CntPercolationAuditTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "references/sample.json").read_text(encoding="utf-8"))

    def audit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "measurements.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/audit_percolation.py"), str(path)],
                                    capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout)

    def test_directions_keep_different_brackets_and_mixed_level(self):
        code, result = self.audit()
        self.assertEqual(code, 0)
        plane, thickness = (result["directions"][key] for key in ("in_plane", "through_plane"))
        self.assertEqual(plane["observed_bracket"], {"below_percent": "0.1", "at_or_above_percent": "0.3"})
        self.assertEqual(thickness["observed_bracket"], {"below_percent": "0.3", "at_or_above_percent": "0.5"})
        self.assertEqual(plane["levels"][1]["state"], "mixed")

    def test_high_detection_limit_cannot_prove_below(self):
        self.data["measurements"][0]["below_detection_s_m"] = "2"
        code, result = self.audit()
        self.assertEqual(code, 1)
        self.assertEqual(result["directions"]["in_plane"]["status"], "no_confirmed_below")

    def test_repeated_specimen_cannot_inflate_replicate_count(self):
        self.data["measurements"][1]["specimen_id"] = "i1"
        self.assertEqual(self.audit()[0], 2)

    def test_opposite_direction_cannot_supply_missing_upper_bound(self):
        self.data["measurements"].pop(4)
        code, result = self.audit()
        self.assertEqual(code, 1)
        self.assertEqual(result["directions"]["in_plane"]["status"], "no_confirmed_above")
        self.assertEqual(result["directions"]["through_plane"]["status"], "bracketed")

    def test_evidence_reversal_has_no_bracket(self):
        for specimen in ("i7", "i8"):
            self.data["measurements"].append({"direction": "in_plane", "loading_percent": "0.4",
                                              "specimen_id": specimen, "conductivity_s_m": "0.8"})
        code, result = self.audit()
        self.assertEqual(code, 1)
        direction = result["directions"]["in_plane"]
        self.assertEqual(direction["status"], "reversal_observed")
        self.assertIsNone(direction["observed_bracket"])
