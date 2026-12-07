import itertools, math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ptpg


class TestPTPG(unittest.TestCase):
    def test_template_round_trip(self):
        sides = [22.0, 31.0, 40.0]
        v = ptpg.template_from_sides(sides)
        self.assertLess(ptpg.feature_distance(ptpg.side_lengths(v), sides), 1e-9)
        # order invariance of the module's sort rule
        for perm in itertools.permutations(v):
            s = ptpg.side_lengths(ptpg.sort_ccw(list(perm)))
            self.assertLess(ptpg.feature_distance(s, sides), 1e-9)

    def test_generator_constraints_and_distance(self):
        o = dict(ptpg.DEFAULTS, runs=3)
        pats = ptpg.generate(o, seed=1)
        self.assertGreaterEqual(len(pats), 3)
        for f in pats:
            self.assertEqual(ptpg.check(f, o), [])
        for f, g in itertools.combinations(pats, 2):
            self.assertGreaterEqual(ptpg.feature_distance(f, g), o["distance"] - 0.3)

    def test_generator_respects_existing(self):
        o = dict(ptpg.DEFAULTS, runs=2)
        first = ptpg.generate(o, seed=2)[:5]
        more = ptpg.generate(o, existing=first, seed=3)
        for f in more:
            for e in first:
                self.assertGreaterEqual(ptpg.feature_distance(f, e), o["distance"] - 0.3)

    def test_fits_base(self):
        o = dict(ptpg.DEFAULTS, base_diameter=32)
        for f in ptpg.generate(dict(o, runs=2), seed=4):
            r = max(math.hypot(*v) for v in ptpg.template_from_sides(f))
            self.assertLessEqual(r, 16 - 2.5 - 1 + 0.1)

    def test_best_single_maximin(self):
        existing = [[20.0, 30.0, 38.0]]
        f, d = ptpg.best_single(existing=existing, seed=5, tries=3000)
        self.assertIsNotNone(f)
        self.assertGreater(d, 6)

    def test_foundry_export_format(self):
        p = ptpg.foundry_pattern(3, [22.0, 31.0, 40.0])
        self.assertEqual(set(p), {"id", "name", "vertices", "sides", "tolerance", "rotationOffset", "jitter", "source"})
        self.assertAlmostEqual(sum(v["x"] for v in p["vertices"]), 0, places=2)


if __name__ == "__main__":
    unittest.main()
