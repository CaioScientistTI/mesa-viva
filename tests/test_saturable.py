"""Contract tests for the isolated saturable hypothesis."""

import unittest

from mesa_viva.server import saturable_experiment


class SaturableHypothesisTests(unittest.TestCase):
    def test_reference_contract_is_honest(self):
        result = saturable_experiment(0.7, 0.5, 100)
        experiment = result["experiment"]
        self.assertAlmostEqual(experiment["response"], 58.33333333333333)
        self.assertEqual(experiment["epistemic_level"], "hypothesis")
        self.assertFalse(experiment["biologically_validated"])
        self.assertIsNone(experiment["observations"])
        self.assertEqual(len(experiment["curve"]), 101)

    def test_invalid_parameters_are_rejected(self):
        for args in [(-0.1, 0.5, 100), (0.7, 1e-300, 100), (0.7, 0.5, True)]:
            with self.assertRaises((TypeError, ValueError)):
                saturable_experiment(*args)
