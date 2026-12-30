"""Regression tests for embedded dataset and the local workbench API."""
import json
import re
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mesa_viva.server import create_server

ROOT = Path(__file__).resolve().parents[1]


class WorkbenchRepairTests(unittest.TestCase):
    def test_embedded_data_is_complete(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        original = json.loads(
            (ROOT / "data/processed/mesa_viva_workbench_data.json").read_text(encoding="utf-8")
        )
        block = re.search(
            r'<script id="mesa-viva-data" type="application/json">(.*?)</script>',
            html, re.DOTALL,
        )
        self.assertIsNotNone(block)
        self.assertEqual(json.loads(block.group(1)), original)
        for marker in ("MESA_VIVA_EMBEDDED_DATA", "MESA_VIVA_SATURABLE_REF"):
            for suffix in ("START", "END"):
                self.assertEqual(html.count(f"<!-- {marker}_{suffix} -->"), 1)
        self.assertNotIn("MESA_VIVA_SATURABLE_REF_END -->10957", html)
        self.assertIn('src="saturable.js"', html)

    def test_niche_is_labeled_and_has_data(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        self.assertIn('id="tab-niche"', html)
        self.assertIn('src="niche.js"', html)
        self.assertIn("Não é uma reconstrução espacial", html)
        data = json.loads((ROOT / "data/processed/mesa_viva_workbench_data.json").read_text(encoding="utf-8"))
        for key in ("mckellar_10", "demicheli_all_10", "demicheli_non_facs_10"):
            self.assertTrue(data["observed_summary"][key])
            self.assertTrue(all("prop_mean" in row for row in data["observed_summary"][key]))

    def test_scientific_language_is_explicit(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        visible = re.split(r'<script id="mesa-viva-data"', html, maxsplit=1)[0]
        self.assertIn("N = 35 réplicas biológicas", visible)
        self.assertIn("154.616 perfis celulares agregados, não independentes", visible)
        self.assertIn("validação externa retrospectiva", visible)
        self.assertIn("feedback bidirecional permanece hipótese", visible)
        self.assertNotRegex(visible, r"(?i)validação (?:externa )?cega|teste cego")
        self.assertIn("PRCC não implica causalidade", html)

    def test_reference_snapshot(self):
        html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        block = re.search(
            r'<script id="mesa-viva-saturable-reference" type="application/json">(.*?)</script>',
            html, re.DOTALL,
        )
        self.assertIsNotNone(block)
        e = json.loads(block.group(1))["experiment"]
        self.assertAlmostEqual(e["response"], 58.33333333333333)
        self.assertFalse(e["biologically_validated"])
        self.assertIsNone(e["observations"])

    def test_http_routes_and_numeric_bounds(self):
        server = create_server(port=0, web_dir=ROOT / "web")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with urlopen(base + "/", timeout=3) as resp:
                self.assertIn(b'mesa-viva-data', resp.read())
            for path in ("/saturable.js", "/saturable.css", "/niche.js", "/niche.css", "/api/health"):
                with urlopen(base + path, timeout=3) as resp:
                    self.assertEqual(resp.status, 200)
            req = Request(
                base + "/api/saturable/experiment",
                data=json.dumps({"signal": 0.712345, "k": 0.5, "amax": 100}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urlopen(req, timeout=3) as resp:
                out = json.load(resp)
            self.assertIn("0.712345", out["reproducibility"]["cli_command"])
            self.assertEqual(len(out["experiment"]["curve"]), 101)
            for k in ("1e-300", "1e300"):
                with self.assertRaises(HTTPError) as caught:
                    urlopen(base + "/api/saturable/experiment?k=" + k, timeout=3)
                self.assertEqual(caught.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
