import io
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from agent_cost import COLUMNS, nonnegative, read_runs, summarize

ROOT = Path(__file__).resolve().parent
HEADER = ",".join(COLUMNS) + "\n"
SAMPLE = "lean,T01,1,1,0.02,0.01,30\n"


def load(rows):
    return read_runs(io.StringIO(HEADER + rows))


class EvaluationTests(unittest.TestCase):
    def test_synthetic_break_even(self):
        with (ROOT / "examples/synthetic.csv").open() as data:
            runs = read_runs(data)
        for rate, expected in [(0, ["$0.0533", "$0.1533"]),
                               (12, ["$0.1867", "$0.1867"]),
                               (60, ["$0.7200", "$0.3200"])]:
            self.assertEqual([summarize(run.values(), Decimal(rate))["usd/pass"]
                              for run in runs.values()], expected)

    def test_failed_attempts_and_review_are_charged(self):
        run = load(SAMPLE + "lean,T02,3,0,0.08,0.04,60\n")["lean"]
        result = summarize(run.values(), Decimal(60))
        self.assertEqual(result["attempts"], 4)
        self.assertEqual(result["accepted"], "50.0%")
        self.assertEqual(result["usd/pass"], "$1.6500")

    def test_retry_is_one_success(self):
        run = load("lean,T01,2,1,0.1,0.2,0\n")["lean"]
        result = summarize(run.values(), Decimal(30))
        self.assertEqual(result["first_pass"], "0.0%")
        self.assertEqual(result["accepted"], "100.0%")
        self.assertEqual(result["usd/pass"], "$0.3000")

    def test_no_passes(self):
        run = load("lean,T01,1,0,0.1,0.2,0\n")["lean"]
        self.assertEqual(summarize(run.values(), Decimal(0))["usd/pass"], "n/a")

    def test_reject_missing_or_duplicate_tasks(self):
        with self.assertRaisesRegex(ValueError, "same task IDs"):
            load(SAMPLE + "guided,T02,1,1,0,0,0\n")
        with self.assertRaisesRegex(ValueError, "duplicate task"):
            load(SAMPLE * 2)

    def test_invalid_data(self):
        for invalid in ("", "a,b,1,0,1,1", "a,b,1,1,0,1,1,1", "a,b,0,1,1,1,1",
                        "a,,1,1,1,1,1", "a,b,1,yes,1,1,1", "a,b,1,0,0,-1,0",
                        "a,b,1,1,NaN,0,1", "a,b,2,0,0,0,inf"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                load(invalid)

    def test_bad_headers(self):
        for header in ("workflow,task_id", HEADER.replace("tools_usd", "model_usd")):
            with self.assertRaisesRegex(ValueError, "columns"):
                read_runs(io.StringIO(header))

    def test_invalid_rate(self):
        for number in ("-0.001", "nan", "Infinity", "free"):
            with self.subTest(number=number), self.assertRaises(ValueError):
                nonnegative(number)

    def test_cli(self):
        args = [sys.executable, "-B", "agent_cost.py", "examples/synthetic.csv", "--hourly"]
        result = subprocess.run(args + ["60"], cwd=ROOT, capture_output=True,
                                text=True, check=True)
        self.assertIn("$0.3200", result.stdout)
        failure = subprocess.run(args + ["-1"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(failure.returncode, 2)
        self.assertIn("nonnegative", failure.stderr)


if __name__ == "__main__":
    unittest.main()
