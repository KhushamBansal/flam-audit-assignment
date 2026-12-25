import csv
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "partA"))
from audit import ablation, interval, metrics, SPECS, LANGS
from partB.check import LOG, capacity, replay


class AuditTests(unittest.TestCase):
    def test_spaces(self):
        for sep, old in [("  ", 3), ("\t", 1), ("\u00a0", 1)]:
            lines = ["a" + sep + "b"]
            self.assertEqual(ablation(lines, list, "v0")[3], old)
            self.assertEqual(ablation(lines, list, "split")[3], 2)

    def test_case_and_cluster(self):
        self.assertEqual(metrics(["GPU कि"], list), [(6, 2, 5, 6, 10)])
        self.assertEqual(
            ablation(["GPU"], lambda s: list(s) if s == "gpu" else [1], "case")[2], 1
        )

    def test_weighting(self):
        self.assertEqual(ablation(["a", "a b c"], list, "pool")[0], 6 / 4)
        self.assertAlmostEqual(ablation(["a", "a b c"], list, "v0")[0], (1 + 5 / 3) / 2)

    def test_blank(self):
        for lines in ([], ["hi", " "]):
            with self.assertRaises(ValueError):
                metrics(lines, list)

    def test_pairing(self):
        self.assertEqual(interval([1, 3], [3, 5], ["a", "a"]), (2, 2))

    def test_coverage(self):
        with open("partA/counts.csv") as f:
            rows = list(csv.DictReader(f))
        keys = {(r["encoding"], r["lang"], int(r["line"])) for r in rows}
        self.assertEqual(len(keys), len(rows))
        self.assertEqual(
            keys, {(s, l, i) for s in SPECS for l in LANGS for i in range(1, 1013)}
        )

    def test_capacity(self):
        size, budget, slots = capacity()
        self.assertEqual((size, budget, int(slots)), (114688, 12080000000, 25))
        self.assertEqual(capacity(4)[2], slots * 2)

    @unittest.skipUnless(LOG.is_file(), "Original Flam benchmark log not provided")
    def test_log(self):
        with redirect_stdout(io.StringIO()):
            rates = replay()
        self.assertEqual(len(rates), 13)
        self.assertAlmostEqual(rates[3584, 24], 200.916, places=3)
        self.assertGreater(rates[3584, 24], rates[3584, 48])


class SarvamTests(unittest.TestCase):
    def test_hf_counts_match_evidence(self):
        with open("partA/counts_hf.csv") as f:
            rows = list(csv.DictReader(f))
        keys = {(r["lang"], int(r["line"])) for r in rows}
        self.assertEqual(len(keys), len(rows))
        self.assertEqual(keys, {(l, i) for l in LANGS for i in range(1, 1013)})
        totals = {}
        for r in rows:
            totals[r["lang"]] = totals.get(r["lang"], 0) + int(r["tokens"])
        with open("evidence/hf.txt") as f:
            printed = {p[0]: int(p[1]) for p in (line.split() for line in f) if p and p[0] in LANGS}
        self.assertEqual(totals, printed)
