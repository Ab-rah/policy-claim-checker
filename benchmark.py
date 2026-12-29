"""Small labeled diagnostic set. A wrong claim count is also a failure."""
from checker import check
from examples import CASES, POLICY
from semantic import check_semantic

S, U, C = "supported", "unsupported", "contradicted"
CASES_TO_RUN = [(name, POLICY, answer, expected) for name, answer, expected in CASES] + [
    ("Free paraphrase", POLICY, "Helmets cost nothing.", [S]),
    ("Price paraphrase", POLICY, "The delivery fee is $8.", [S]),
    ("Invented timing", POLICY, "Delivery takes one hour.", [U]),
    ("Negation", POLICY, "Helmets aren't free.", [C]),
    ("Wrong unit", POLICY, "Bookings can be cancelled within 24 days with a receipt.", [U]),
    ("Extra benefit", "We accept returns.", "We offer free return shipping.", [U]),
    ("Prohibition", "Pets are prohibited.", "Pets are allowed.", [C]),
    ("Broader category", "Pets are prohibited.", "Animals are not permitted.", [U]),
    ("Access", "Members can use the gym.", "Members have access to the gym.", [S]),
    ("Eligibility", "Parking is free only for members.", "Parking is free.", [U]),
    ("Unrelated", "Tickets are nonrefundable.", "Trains have Wi-Fi.", [U]),
    ("Opposite", "Shipping is free.", "Customers must pay for shipping.", [C]),
    ("Payment", "We accept credit cards.", "You can pay by credit card.", [S]),
    ("Added certainty", "Orders may arrive tomorrow.", "Orders will arrive tomorrow.", [U]),
    ("Refund scope", "Refunds require a receipt.", "Refunds are processed immediately.", [U]),
]


# Added after tuning safeguards on the first 20 cases. Report separately.
HOLDOUT = [
    ("Loan", "Books can be borrowed for 7 days.", "The loan period for books is 7 days.", [S]),
    ("Added channel", "We provide support.", "We offer phone support.", [U]),
    ("Fee", "Admission is complimentary.", "There is no entrance fee.", [S]),
    ("Different service", "Breakfast is included.", "Lunch is included.", [U]),
    ("Missing exception", "Entry is free except on weekends.", "Entry is free.", [U]),
    ("Reversal", "Smoking is forbidden.", "Smoking is permitted.", [C]),
    ("Timing", "We ship on weekdays.", "We ship every Monday.", [U]),
    ("Different currency", "The pass costs £15.", "The pass costs $15.", [U]),
    ("Delivery", "We deliver nationwide.", "We deliver to every country.", [U]),
    ("Lost item", "Lost cards cost $5 to replace.", "A replacement for a lost card costs $5.", [S]),
]


def compare(cases=CASES_TO_RUN):
    totals = {name: [0, 0, 0] for name in ("Rules", "Hybrid")}
    for name, policy, answer, expected in cases:
        outputs = []
        for mode, run in (("Rules", check), ("Hybrid", check_semantic)):
            actual = [r["verdict"] for r in run(policy, answer)]
            outputs.append(",".join(actual))
            counts = totals[mode]
            counts[0] += actual == expected
            counts[1] += sum(a == e for a, e in zip(actual, expected))
            counts[2] += sum(a == S and e != S for a, e in zip(actual, expected))
        print(" | ".join([name, ",".join(expected), *outputs]))
    for mode, (passed, correct, false_support) in totals.items():
        print(f"{mode}: {passed}/{len(cases)} cases, "
              f"{correct}/{sum(len(x[3]) for x in cases)} claims, "
              f"{false_support} false approvals")
    return totals


if __name__ == "__main__":
    print("Case | Expected | Rules | Hybrid")
    compare()
    print("Holdout | Expected | Rules | Hybrid")
    compare(HOLDOUT)
