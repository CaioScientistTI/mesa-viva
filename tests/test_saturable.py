"""Invariantes matemáticos, contrato de proveniência e interface de execução."""

import io
import itertools
import json
import math
import unittest
from contextlib import redirect_stderr, redirect_stdout

from mesa_viva.cli import main
from mesa_viva.models.saturable import Parameters, experiment, response


class SaturableTests(unittest.TestCase):
    def test_reference(self):
        self.assertAlmostEqual(response(0.7), 58.33333333333333)

    def test_zero_half_max_and_bounds(self):
        self.assertEqual(response(0), 0)
        self.assertEqual(response(0.5), 50)
        self.assertLess(response(1), 100)

    def test_monotonicity_and_decreasing_gains(self):
        values = [response(i / 100) for i in range(101)]
        gains = [b - a for a, b in itertools.pairwise(values)]
        self.assertTrue(all(g > 0 for g in gains))
        self.assertTrue(all(a > b for a, b in itertools.pairwise(gains)))

    def test_parameter_sensitivity(self):
        self.assertLess(response(0.7, Parameters(k=1)), response(0.7))
        self.assertAlmostEqual(response(0.7, Parameters(amax=200)), 2 * response(0.7))

    def test_invalid_inputs(self):
        for signal in (-1, 1.1, math.nan, math.inf):
            with self.subTest(signal=signal), self.assertRaises(ValueError):
                response(signal)
        for value in (0, -1, math.nan, math.inf):
            with self.subTest(k=value), self.assertRaises(ValueError):
                Parameters(k=value)
            with self.subTest(amax=value), self.assertRaises(ValueError):
                Parameters(amax=value)

    def test_reproducibility_and_comparison(self):
        original = experiment()
        self.assertEqual(original, experiment())
        self.assertEqual(original["delta_reference"], 0)
        changed = experiment(0.9)
        self.assertGreater(changed["delta_reference"], 0)
        self.assertNotEqual(
            changed["configuration_sha256"], original["configuration_sha256"]
        )
        self.assertEqual(len(original["curve"]), 101)

    def test_epistemic_contract(self):
        result = experiment()
        self.assertEqual(result["epistemic_level"], "hypothesis")
        self.assertEqual(result["parameter_origin"], "illustrative")
        self.assertFalse(result["biologically_validated"])
        self.assertIsNone(result["observations"])
        self.assertIsNone(result["uncertainty_interval"])
        self.assertTrue(all(s["epistemic_level"] == "hypothesis" for s in result["suggestions"]))

    def test_cli_json(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["saturable", "--signal", "0.7"]), 0)
        self.assertEqual(json.loads(output.getvalue()), experiment())

    def test_cli_rejects_invalid_signal(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            main(["saturable", "--signal", "70"])
        self.assertEqual(caught.exception.code, 2)
