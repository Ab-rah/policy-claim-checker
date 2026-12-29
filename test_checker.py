import unittest

from checker import check
from examples import POLICY, CASES


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        for name, answer, expected in CASES:
            with self.subTest(name=name):
                records = check(POLICY, answer)
                self.assertEqual([r["verdict"] for r in records], expected)
                for r in records:
                    self.assertTrue(r["reason"])
                    if r["policy_text"] is not None:
                        self.assertIn(r["policy_text"], POLICY)

    def test_negation_and_evidence(self):
        record, = check(POLICY, "Helmets aren't free.")
        self.assertEqual(record["verdict"], "contradicted")
        self.assertEqual(record["policy_text"], "Helmets are free.")

    def test_similar_words_are_insufficient(self):
        for change in ("48 hours", "24 days", "24 business hours"):
            answer = "Bookings can be cancelled within " + change + " with a receipt."
            self.assertEqual(check(POLICY, answer)[0]["verdict"], "unsupported")

    def test_conditions_stay_attached(self):
        rule = "If you book early, helmets are free and delivery is free."
        self.assertEqual(check(rule, "Delivery is free.")[0]["verdict"], "unsupported")

    def test_empty_inputs(self):
        self.assertEqual(check(POLICY, ""), [])
        self.assertEqual(check("", "Delivery is free.")[0]["verdict"], "unsupported")

    def test_order_and_formatting(self):
        result = check(POLICY, "Delivery costs $8; HELMETS  are free!")
        self.assertEqual([r["policy_text"] for r in result],
                         ["Delivery costs $8.", "Helmets are free."])

    def test_not_only_is_not_a_reversal(self):
        result = check("Delivery is free.", "Delivery is not only free.")
        self.assertEqual(result[0]["verdict"], "unsupported")
