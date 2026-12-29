# Policy claim checker

Does a support answer promise more than the policy says? Run five fictional bike rental examples with Python 3.9+ from this directory. No packages, API keys or network access are needed.

```sh
python3 checker.py
```

Try your own text for JSON output, or import `check(reference, answer)` from `checker.py`.

```sh
python3 checker.py --reference 'Helmets are free. Delivery costs $8.' --answer 'Helmets are free and locks are included. Delivery costs $12.'
```

| Claim | Verdict | Why |
| --- | --- | --- |
| Helmets are free | supported | The policy says so. |
| locks are included | unsupported | The policy says nothing about locks. |
| Delivery costs $12. | contradicted | The policy sets the price at $8. |

## How it decides

1. Split both texts at sentence boundaries, semicolons and newlines. Split “and” or “but” when each side has a recognized verb and no recognized condition could apply to both.
2. Compare complete statements after normalizing case, whitespace, trailing periods and exclamation marks, and a few contractions. Keeping conditions matters. If cancellation requires a receipt, repeating the deadline alone leaves the claim unsupported.
3. Flag direct negation changes and different fixed prices in otherwise matching statements. Treat other differences as unsupported. For example, a changed deadline may need interpretation.
4. For unsupported claims, show a related policy excerpt when the word sequence similarity exceeds 0.55. This heuristic only selects context. It never determines a verdict. A null `policy_text` means no excerpt was selected.

**Unsupported means the checker couldn't verify the claim.** A reviewer still needs to decide whether it is true.

## Verify

```sh
python3 -m unittest -v
```

The tests run the same cases as the demo and check edge cases including negation, changed units, shared conditions and empty text.

## Limits and next improvement

Use short, self-contained English statements. The splitter can miss compound claims or detach a qualifier it doesn't recognize. It can't resolve exceptions across sentences, detect omitted facts, or reconcile conflicting policies. An exact match takes precedence.

“Helmets cost nothing” is a valid paraphrase of “Helmets are free” that this checker misses. I'd collect reviewer-labeled paraphrases paired with near misses such as “Helmets are free for members” and test small wording rules against both before expanding what counts as supported.
