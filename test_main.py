import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

def cli(path):
    return subprocess.run([sys.executable, str(HERE / "main.py"), str(path)],
                          capture_output=True, text=True, check=False)

class ReceiptCLI(unittest.TestCase):
    def run_data(self, data):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "input.json"
            filename.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
            return cli(filename)

    def variant(self, plan, export):
        return self.run_data({"variants":{"blue":{"planned":plan,"exported":export}}})

    def findings(self, plan, export, code):
        proc = self.variant(plan, export)
        self.assertEqual(proc.returncode, 1)
        self.assertIn(code, [x["code"] for x in json.loads(proc.stdout)["variants"][0]["findings"]])

    def test_demo(self):
        proc = cli(HERE / "demo.json")
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report["issue_count"], 3)
        basic, color = report["variants"]
        self.assertEqual(basic["status"], "MATCH")
        self.assertEqual([x["delta"] for x in color["sku_counts_per_board"]], [0,1,0])
        self.assertEqual(proc.stdout, cli(HERE / "demo.json").stdout)

    def test_match(self):
        self.assertEqual(self.variant({"D1":"A","D2":None},{"D1":"A"}).returncode, 0)

    def test_empty_export_for_all_dnp(self):
        self.assertEqual(self.variant({"D1":None},{}).returncode, 0)

    def test_missing(self):
        self.findings({"D1":"A"}, {}, "MISSING_POPULATION")

    def test_unknown(self):
        self.findings({"D1":None}, {"D2":"A"}, "UNKNOWN_REFERENCE")

    def test_dnp(self):
        self.findings({"D1":None}, {"D1":"A"}, "POPULATED_DNP")

    def test_wrong_sku_case_sensitive(self):
        self.findings({"D1":"A"}, {"D1":"a"}, "WRONG_SKU")

    def test_invalid_types(self):
        for plan, export in [({},{}), ({"D1": True},{}), ({"D1":"A"},{"D1":None}),
                             ({"bad ref":"A"}, {}), ({"D1":"A"}, ["A"])]:
            with self.subTest(plan=plan, export=export):
                self.assertEqual(self.variant(plan, export).returncode, 2)

    def test_malformed_and_duplicate(self):
        for data in ['x', '{"variants":{},"variants":{}}', '['*1500 + ']'*1500]:
            proc = self.run_data(data)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)

    def test_missing_file(self):
        self.assertEqual(cli(HERE / "absent.json").returncode, 2)

if __name__ == "__main__":
    unittest.main()
