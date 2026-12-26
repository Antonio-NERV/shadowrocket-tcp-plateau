"""Regression tests for the public recording. No live connections."""
from collections import Counter
import unittest
from xml.etree import ElementTree

import analyze as a


class Recording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames = a.load("sockets")
        cls.probes = a.load("probes")
        cls.s = a.socket_summary(cls.frames)
        cls.p, cls.joined = a.compare(cls.frames, cls.probes)

    def test_sampling(self):
        self.assertEqual((self.s["frames"], self.s["span_s"]), (1050, 1081))
        self.assertEqual(len(self.s["missing_seconds"]), 32)
        self.assertEqual([g["frames"] for g in self.s["adjacent_high_groups"]], [54, 139, 7])
        self.assertEqual(len(self.s["gap_free_high_runs"]), 11)
        self.assertEqual(self.s["longest_peak_run_frames"], 28)

    def test_scope(self):
        self.assertEqual(self.s["peak"], 510)
        self.assertEqual(self.s["at_peak"], 97)
        self.assertEqual(self.s["peak_with_peer"], 516)
        self.assertEqual(self.s["with_peer_above_512"], 156)
        self.assertEqual(self.s["all_est_at_filtered_peak"], dict(min=612, median=619, max=627))
        self.assertFalse(any(431 <= f["est"] <= 501 for f in self.frames))
        self.assertEqual(sum(f["est"] >= 508 for f in self.frames), 178)

    def test_waiting(self):
        for k, values in (("high", (200, 200, 36, 111, 127)), ("lower", (850, 32, 0, 0, 0))):
            b = self.s[k]
            self.assertEqual((b["frames"], b["syn_positive"], b["syn"]["median"],
                              b["client_syn_positive"], b["relay_syn_positive"]), values)

    def test_denominators(self):
        self.assertEqual(len(self.probes), 109)
        self.assertEqual(Counter(p["rc"] for p in self.probes), {0: 95, 28: 14})
        for k, successes, sample_sizes in (("all", [23, 19, 30, 23], [30, 19, 30, 30]),
                                            ("complete", [15, 19, 19, 15], [19] * 4)):
            for path, ok, n in zip(a.PATHS, successes, sample_sizes):
                self.assertEqual(self.p[k][path], dict(ok=ok, n=n))
        self.assertEqual(self.p["http_offset_ms"], dict(min=59.245, median=75.734, max=85.096))

    def test_unmatched(self):
        self.assertEqual([r["round"] for r in self.joined if r["est"] is None], [1, 2, 3, 30])
        self.assertEqual([r["round"] for r in self.joined if r["http_ok"] is None], list(range(1, 12)))
        self.assertEqual(self.p["by_band_all"]["high"]["default"], dict(ok=2, n=7))
        self.assertEqual(self.p["by_band_all"]["lower"]["default"], dict(ok=19, n=19))

    def test_counterexample(self):
        for path in ("default", "xr"):
            self.assertEqual(self.p[path + "_failed_complete_rounds"], [16, 17, 18, 19])
        self.assertEqual([(r["est"], r["syn"], r["default_ok"]) for r in self.joined[15:20]],
                         [(510, 187, 0), (510, 180, 0), (510, 191, 0), (509, 29, 0), (509, 33, 1)])

    def test_separate_incident(self):
        data = a.earlier(a.load("incident"))
        self.assertEqual(data["route_rows"], 823)
        self.assertEqual(data["interval_ms"], 194787)
        self.assertEqual(data["checks_during_interval"]["tcp_ok"], dict(ok=1, n=6))
        self.assertEqual(data["checks_during_interval"]["hy_ok"], dict(ok=6, n=6))

    def test_duplicate_round_rejected(self):
        with self.assertRaises(ValueError):
            a.compare(self.frames, self.probes + [self.probes[-1]])

    def test_svg(self):
        svgs = [text for name, text in a.build().items() if name.endswith(".svg")]
        self.assertEqual(len(svgs), 4)
        for svg in svgs:
            root = ElementTree.fromstring(svg)
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")


if __name__ == "__main__":
    unittest.main()
