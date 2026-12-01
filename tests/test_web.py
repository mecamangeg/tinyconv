import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const fs = require("fs");
const root = process.argv[1];
const els = {};
const el = (id) => (els[id] ||= { id, value: "", textContent: "", hidden: false,
  addEventListener() {}, replaceChildren() {} });
global.document = { getElementById: el };
global.Option = function (t, v) { this.text = t; this.value = v; };
global.fetch = async () => ({ ok: true, json: async () => JSON.parse(fs.readFileSync(root + "/web/units.json", "utf8")) });
el("value").value = "1"; el("src").value = "km"; el("dst").value = "m"; el("category").value = "length";
const src = fs.readFileSync(root + "/web/app.js", "utf8");
setTimeout(() => {
  // start() has loaded UNITS; re-run show() with the chosen pair.
  el("src").value = "km"; el("dst").value = "m"; el("value").value = "5";
  global.__show();
  console.log(JSON.stringify([els.rate.textContent, els.result.textContent]));
}, 50);
new Function(src + "\nglobal.__show = show;")();
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Rate(unittest.TestCase):
    def test_rate_km_to_m(self):
        out = subprocess.run(["node", "-e", HARNESS, str(ROOT)], capture_output=True, text=True, check=True).stdout
        rate, result = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(rate, "1 km = 1000 m")
        self.assertEqual(result, "5 km = 5000 m")


if __name__ == "__main__":
    unittest.main()
