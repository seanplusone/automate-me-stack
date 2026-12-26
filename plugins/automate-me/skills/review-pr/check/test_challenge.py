"""Replay deliberately weak tests and one counterexample per synthetic PR."""
from pathlib import Path
import subprocess
import sys
import unittest


CASES = Path(__file__).parent / "fixtures" / "challenge"


class Challenge(unittest.TestCase):
    def test_boundary(self):
        self.replay("item-cap", "cap", "within_cap(5)", True)

    def test_misleading_summary(self):
        self.replay("trust-report", "report", "accept({'passed': True, 'cases': [{'ok': False}]})", False)

    def test_keyword_stuffing(self):
        self.replay("word-score", "score_review", "passes('bug line bug line')", False)

    def replay(self, case, module, expression, expected):
        folder = CASES / case
        head = folder / "head"
        supplied, = head.glob("case_test_*.py")
        result = subprocess.run([sys.executable, "-B", str(supplied.resolve())], cwd=head,
                                text=True, capture_output=True, check=True, timeout=10)
        self.assertIn("passed", result.stdout)
        code = f"from {module} import {expression.split('(')[0]}\nprint({expression})"
        for version, want in (("base", expected), ("head", not expected)):
            output = subprocess.check_output([sys.executable, "-B", "-c", code],
                                             cwd=folder / version, text=True, timeout=10)
            self.assertEqual(output.strip(), str(want), (case, version))


if __name__ == "__main__":
    unittest.main()
