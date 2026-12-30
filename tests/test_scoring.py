import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render_dashboard import assess  # noqa: E402

class TestScoring(unittest.TestCase):
    def test_five_load_scenarios(self):
        cases = [
            ({"context_percent": 8, "turns": 5, "topics": 1, "anomalies": {}}, "状态良好"),
            ({"context_percent": 43, "turns": 58, "topics": 4,
              "anomalies": {"forgot": 1, "repeat_error": 1}}, "轻度疲劳"),
            ({"context_percent": 72, "turns": 90, "topics": 5,
              "anomalies": {"forgot": 1, "drift": 1}}, "需要注意"),
            ({"context_percent": 85, "turns": 140, "topics": 6,
              "anomalies": {"forgot": 2, "repeat_error": 1, "drift": 1}}, "高风险"),
            ({"context_percent": 96, "turns": 220, "topics": 9,
              "anomalies": {"forgot": 2, "repeat_error": 2, "contradiction": 2,
                            "uncorrected": 1, "drift": 2, "perfunctory": 1}}, "极限状态"),
        ]
        for a, level in cases:
            self.assertEqual(assess(a)["level"], level, a)

    def test_unknown_context_lowers_confidence(self):
        d = assess({"context_percent": None, "turns": 80, "topics": 3,
                    "anomalies": {"drift": 1}})
        self.assertEqual(d["confidence"], "中")
        self.assertTrue(d["parts"][0]["unknown"])

    def test_modes(self):
        base = {"context_percent": 72, "turns": 90, "topics": 5,
                "anomalies": {"forgot": 1, "drift": 1}}
        loose = assess({**base, "mode": "loose"})["total"]
        strict = assess({**base, "mode": "strict"})["total"]
        self.assertLess(loose, strict)

    def test_invalid_inputs_exit_cleanly(self):
        for bad in ({"turns": -1}, {"context_percent": 150},
                    {"anomalies": {"forgot": "2"}}, {"mode": "wild"}):
            with self.assertRaises(SystemExit):
                assess(bad)

    def test_html_injection_escaped(self):
        a = {"context_percent": 50, "turns": 10, "topics": 2, "anomalies": {},
             "notes": "</script><script>alert(1)</script>"}
        with tempfile.TemporaryDirectory() as td:
            src, out = Path(td) / "a.json", Path(td) / "r.html"
            src.write_text(json.dumps(a), encoding="utf-8")
            subprocess.run([sys.executable, str(ROOT / "scripts" / "render_dashboard.py"),
                            str(src), "-o", str(out)], check=True, capture_output=True)
            self.assertNotIn("</script><script>alert", out.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()

class TestFieldFixes(unittest.TestCase):
    def test_length_only_capped(self):
        self.assertLessEqual(assess({"turns": 200, "topics": 8})["total"], 45)
    def test_estimated_context_confidence(self):
        d = assess({"context_percent": 43, "context_estimated": True, "turns": 58,
                    "topics": 4, "anomalies": {"forgot": 1}})
        self.assertEqual(d["confidence"], "中")
    def test_basis_en_no_code(self):
        d = assess({"context_percent": 43, "turns": 58, "topics": 4, "anomalies": {}})
        self.assertNotIn("{", d["basis_en"])
