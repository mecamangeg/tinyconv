import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from tinyconv import __version__, units
from tinyconv.__main__ import main

ROOT = Path(__file__).resolve().parent.parent


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Cli(unittest.TestCase):
    def test_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)
        self.assertEqual(out.getvalue().strip(), f"tinyconv {__version__}")
        self.assertEqual(__version__, "0.1.0")

    def test_convert(self):
        code, out, _ = run("5", "km", "mi")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "5 km = 3.10686 mi")

    def test_unknown_unit_exits_2(self):
        code, _, err = run("1", "cubit", "m")
        self.assertEqual(code, 2)
        self.assertIn("unknown unit: cubit", err)

    def test_names_case_insensitive(self):
        code, out, _ = run("5", "Kilometre", "MILE")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "5 km = 3.10686 mi")

    def test_symbols_stay_case_sensitive(self):
        code, out, _ = run("100", "C", "F")
        self.assertEqual((code, out.strip()), (0, "100 C = 212 F"))

    def test_unknown_unit_suggests(self):
        code, _, err = run("1", "kms", "m")
        self.assertEqual(code, 2)
        self.assertIn("unknown unit: kms (did you mean km", err)

    def test_list_groups_by_category(self):
        code, out, _ = run("--list")
        self.assertEqual(code, 0)
        for cat in units.categories():
            self.assertIn(f"{cat}:", out)
        for u in units.UNITS:
            self.assertIn(u.name, out)
        self.assertLess(out.index("length:"), out.index("mass:"))

    def test_missing_arguments(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            main(["5", "km"])

    def test_export_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "units.json")
            code, _, _ = run("--export-json", path)
            self.assertEqual(code, 0)
            self.assertEqual(json.load(open(path)), units.as_json_data())


class WebTable(unittest.TestCase):
    def test_web_units_json_is_current(self):
        """web/units.json must match the table: run `make web` after changing units."""
        with open(ROOT / "web" / "units.json", encoding="utf-8") as f:
            self.assertEqual(json.load(f), units.as_json_data())

    def test_rate_line_is_wired(self):
        """The one-unit rate line exists and is refreshed by show(), which every change calls."""
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="rate"', html)
        self.assertIn('$("rate").textContent', js)
        show = js[js.index("function show()"):js.index("function pickCategory")]
        self.assertIn('$("rate")', show)
        self.assertIn("convert(1, a, b)", show)
        # category, unit changes and swap all go through show()
        self.assertIn('addEventListener("change", show)', js)
        self.assertGreaterEqual(js.count("show();"), 2)


if __name__ == "__main__":
    unittest.main()
