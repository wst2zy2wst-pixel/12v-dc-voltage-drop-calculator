import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest

import voltage_drop as dc

ROOT = Path(__file__).resolve().parent


class VoltageDropTests(unittest.TestCase):
    def test_reference_geometry(self):
        # AWG 36 is 0.005 in in diameter. AWG 4/0 is 0.460 in.
        for gauge, mm in [(36, 0.127), ("4/0", 11.684), (12, 2.0525253884939483)]:
            r = dc.evaluate(gauge, 1, 1)
            self.assertAlmostEqual(r.loop_ohms, 4 / (58 * 3.141592653589793 * mm**2))
        self.assertEqual(dc.evaluate(0, 1, 1), dc.evaluate("1/0", 1, 1))

    def test_scaling(self):
        a = dc.evaluate(12, 5, 2)
        b = dc.evaluate(12, 10, 2)
        self.assertAlmostEqual(b.loss_w, a.loss_w * 4)
        self.assertAlmostEqual(b.drop_v, dc.evaluate(12, 5, 4).drop_v)
        self.assertAlmostEqual(a.load_v + a.drop_v, 12)
        warm = dc.evaluate(12, 5, 2, temp_c=70)
        self.assertAlmostEqual(warm.drop_v / a.drop_v, 1.1965)

    def test_all_44_gauges(self):
        self.assertEqual(len(dc.GAUGES), 44)
        last = float("inf")
        for label in dc.GAUGES:
            row = dc.evaluate(label, 1, 1)
            self.assertLess(row.drop_v, last)
            last = row.drop_v
            selected = dc.smallest(1, 1, target=row.drop_pct * 1.000001, all_sizes=True)
            self.assertEqual(selected.awg, label)

    def test_target_and_filter(self):
        self.assertEqual(dc.smallest(10, 9.144).awg, "10")
        self.assertIsNone(dc.smallest(100, 500))
        limit = dc.evaluate(13, 1, 1).drop_pct * 1.001
        self.assertEqual(dc.smallest(1, 1, target=limit).awg, "12")
        self.assertEqual(dc.smallest(1, 1, target=limit, all_sizes=True).awg, "13")
        self.assertIsNone(dc.evaluate(40, 100, 50).load_v)

    def test_invalid_values(self):
        for n in [0, -1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                dc.smallest(n, 1)
            with self.assertRaises(ValueError):
                dc.evaluate(12, 1, n)
        for options in (dict(target=100), dict(target=0), dict(temp_c=101), dict(volts=0)):
            with self.assertRaises(ValueError):
                dc.smallest(1, 1, **options)
        for gauge in ["5/0", -1, 41, "1.5"]:
            with self.assertRaises(ValueError):
                dc.evaluate(gauge, 1, 1)

    def test_reference_csv(self):
        stream = io.StringIO()
        dc.examples(stream)
        self.assertEqual(stream.getvalue(), (ROOT / "loads-12v.csv").read_text())
        rows = list(csv.DictReader(stream.getvalue().splitlines()))
        self.assertEqual(len(rows), 40)
        for row in rows:
            self.assertLessEqual(float(row["drop_pct"]), 3)
            self.assertEqual(row["ampacity_checked"], "no")

    def test_cli(self):
        def run(args, code=0):
            result = subprocess.run([sys.executable, str(ROOT / "voltage_drop.py"), *args.split()],
                                    capture_output=True, text=True, encoding="utf-8",
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            self.assertEqual(result.returncode, code, result.stderr)
            return result.stdout
        base = run("--amps 10 --length 15")
        self.assertEqual(base, run("--watts 120 --length 30 --loop"))
        self.assertEqual(base, run("--amps 10 --length 4.572 --unit m"))
        self.assertIn("0.476476 V", run("--amps 10 --length 15 --awg 12"))
        self.assertIn("No listed size", run("--amps 100 --length 500 --unit m", 1))
        self.assertIn("infeasible", run("--amps 100 --length 50 --awg 40", 1))
        run("--amps 10 --watts 120 --length 1", 2)
        run("--watts 120 --volts 0 --length 1", 2)


if __name__ == "__main__":
    unittest.main()
