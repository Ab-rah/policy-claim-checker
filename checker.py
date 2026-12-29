"""Check short English claims against self-contained policy statements."""
import argparse
import json
import re
from decimal import Decimal
from difflib import SequenceMatcher

BOUNDARY = re.compile(r"(?<=[.!?])\s+|[;\n]+")
JOIN = re.compile(r",?\s+(?:and|but)\s+", re.I)
VERB = re.compile(r"\b(?:is|are|can|must|will|may|costs|takes|ships)\b", re.I)
CONDITION = re.compile(r"\b(?:if|unless|except|when|only|provided|with|without)\b", re.I)


def statements(text):
    for part in BOUNDARY.split(text):
        part = part.strip()
        if not part:
            continue
        clauses = JOIN.split(part)
        # Keep shared conditions and lists together.
        if not CONDITION.search(part) and all(VERB.search(c) for c in clauses):
            yield from clauses
        else:
            yield part


def normalize(text):
    text = " ".join(text.casefold().split()).rstrip(".!")
    text = re.sub(r"\b(is|are|do|does)n['’]t\b", r"\1 not", text)
    return re.sub(r"\b(can't|can’t|cannot)\b", "can not", text)


def conflict(a, b):
    # Only infer a reversal when the rest of the statement is identical.
    for positive, negative in ((a, b), (b, a)):
        if " not " not in positive and " not " in negative and " not only " not in negative:
            if re.sub(r"\b(is|are|can|will) not ", r"\1 ", negative, count=1) == positive:
                return "The policy states the opposite."

    # A fixed price is exclusive. Deadlines and ranges need different logic.
    price = r"(.+ (?:costs|is)) ([$£€])(\d+(?:\.\d{1,2})?)"
    x, y = re.fullmatch(price, a), re.fullmatch(price, b)
    if x and y and x.groups()[:2] == y.groups()[:2]:
        if Decimal(x[3]) != Decimal(y[3]):
            return "The policy gives a different fixed price."


def check(reference, answer):
    """Return one JSON-compatible record per detected claim, in answer order."""
    policy = {normalize(s): s for s in statements(reference)}
    results = []
    for claim in statements(answer):
        key = normalize(claim)
        verdict, reason, evidence = "unsupported", "No matching policy statement.", None
        if key in policy:
            verdict, reason, evidence = "supported", "Matches the policy.", policy[key]
        else:
            best = 0.55
            for rule, original in policy.items():
                difference = conflict(key, rule)
                if difference:
                    verdict, reason, evidence = "contradicted", difference, original
                    break
                # Similarity selects context for a reviewer. It cannot grant support.
                score = SequenceMatcher(None, key.split(), rule.split()).ratio()
                if score > best:
                    best, evidence = score, original
                    reason = "Related wording, but the full claim could not be verified."
        results.append(dict(claim=claim, verdict=verdict, reason=reason, policy_text=evidence))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference")
    parser.add_argument("--answer")
    parser.add_argument("--semantic", action="store_true", help="verify unmatched claims with local models")
    args = parser.parse_args()
    run = check
    if args.semantic:
        from semantic import check_semantic
        run = check_semantic
    if args.reference is None and args.answer is None:
        from examples import POLICY, CASES
        print("Policy:", POLICY)
        for name, answer, _ in CASES:
            print("\n" + name, answer)
            for item in run(POLICY, answer):
                print(f"  {item['verdict']:13} {item['claim']} — {item['reason']}")
                if item["policy_text"]:
                    print(" " * 16 + "Policy:", item["policy_text"])
    elif args.reference is None or args.answer is None:
        parser.error("supply both --reference and --answer, or neither for the demo")
    else:
        print(json.dumps(run(args.reference, args.answer), indent=2, ensure_ascii=False))
