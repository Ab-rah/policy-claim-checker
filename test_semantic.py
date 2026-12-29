import os
import unittest

from checker import check
from semantic import check_semantic, compatible, verify


class FakeInference:
    def __init__(self, scores):
        self.scores = scores

    def infer(self, pairs):
        return self.scores


class GuardTests(unittest.TestCase):
    def test_rules_short_circuit(self):
        policy = "Delivery costs $8."
        answer = "Delivery costs $8. Delivery costs $12."
        self.assertEqual(check_semantic(policy, answer, engine=object()), check(policy, answer))

    def test_quantity_and_condition(self):
        self.assertFalse(compatible("Ready in 2 days.", "Ready in 2 hours."))
        self.assertFalse(compatible("Free only for members.", "Free."))
        self.assertFalse(compatible("Costs $8.", "Costs £8."))
        self.assertFalse(compatible("It may arrive.", "It will arrive."))

    def test_scope_and_requirements(self):
        self.assertFalse(compatible("Bikes are banned.", "Vehicles are not allowed."))
        self.assertFalse(compatible("Returns require proof.", "Returns are instant."))
        self.assertTrue(compatible("Bikes are banned.", "Bikes are forbidden."))

    def test_uncertainty_and_disagreement(self):
        for scores in ([("entailment", .55)], [("neutral", .99)],
                       [("entailment", .99), ("contradiction", .97)], []):
            record = check("", "Parking is free.")[0]
            verify(record, ["Parking costs nothing.", "Parking costs money."], FakeInference(scores))
            self.assertEqual(record["verdict"], "unsupported")

    def test_high_model_score_cannot_override_condition(self):
        record = check("", "Parking is free.")[0]
        verify(record, ["Parking is free with a permit."], FakeInference([("entailment", .999)]))
        self.assertEqual(record["verdict"], "unsupported")


@unittest.skipUnless(os.getenv("RUN_MODELS") == "1", "set RUN_MODELS=1 for optional integration tests")
class IntegrationTests(unittest.TestCase):
    def test_comparison(self):
        from benchmark import compare
        results = compare()
        self.assertGreater(results["Hybrid"][1], results["Rules"][1])
        self.assertLessEqual(results["Hybrid"][2], results["Rules"][2])

    def test_holdout_comparison(self):
        from benchmark import HOLDOUT, compare
        results = compare(HOLDOUT)
        for mode in ("Rules", "Hybrid"):
            self.assertGreaterEqual(results[mode][1], 6)
            self.assertLessEqual(results[mode][2], 1)

    def test_paraphrase(self):
        policy = "Helmets are free."
        claim = "Helmets cost nothing."
        self.assertEqual(check(policy, claim)[0]["verdict"], "unsupported")
        result, = check_semantic(policy, claim)
        self.assertEqual(result["verdict"], "supported")
        self.assertEqual(result["policy_text"], policy)

    def test_ui(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file("app.py", default_timeout=120).run()
        for mode in ("Rules", "Hybrid", "Compare"):
            app.radio[0].set_value(mode).run()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertIn("3 claims", app.subheader[0].value)
        self.assertEqual(sum("**Hybrid**" in m.value for m in app.markdown), 3)
        app.text_area[0].set_value("")
        app.button[0].click().run()
        self.assertTrue(app.warning)
