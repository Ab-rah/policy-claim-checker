# Policy claim checker

Check an AI support reply against a policy, one claim at a time. Each result includes a verdict, a reason and the relevant policy wording when available.

| Mode | When to use it | Entry point |
| --- | --- | --- |
| Rules (default) | Check direct matches and explicit conflicts offline | [checker.py](checker.py) |
| Hybrid | Check unresolved claims for paraphrases using local models | [semantic.py](semantic.py) |
| Compare | Inspect both verdicts side by side and download JSON | [Streamlit setup](#optional-hybrid-checker-and-streamlit-app) |

## Quick start

Clone the repository once, or skip this step if you already have a checkout.

```sh
git clone https://github.com/Ab-rah/policy-claim-checker.git
cd policy-claim-checker
```

Run the five [bike rental examples](examples.py) with Python 3.9+. The default checker needs no extra packages, API keys or network access.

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

[Project guide](./project.md)

## Architecture

![policy-claim-checker — Architecture](docs/diagrams/readme-1.png)

[Open full-size diagram](docs/diagrams/readme-1.png) · [Mermaid source](docs/diagrams/readme-1.mmd)

## How rules mode decides

1. Split both texts at sentence boundaries, semicolons and newlines. Split “and” or “but” when each side has a recognized verb and no recognized condition could apply to both.
2. Compare complete statements after normalizing case, whitespace, trailing periods and exclamation marks, and a few contractions. Keeping conditions matters. If cancellation requires a receipt, repeating the deadline alone leaves the claim unsupported.
3. Flag direct negation changes and different fixed prices in otherwise matching statements. Treat other differences as unsupported. For example, a changed deadline may need interpretation.
4. For unsupported claims, show a related policy excerpt when the word sequence similarity exceeds 0.55. This heuristic only selects context. It never determines a verdict. A null `policy_text` means no excerpt was selected.

**Unsupported means the checker couldn't verify the claim.** A reviewer still needs to decide whether it is true.

## Verify

```sh
python3 -m unittest -v
```

The [baseline tests](test_checker.py) run the same cases as the demo and check edge cases including negation, changed units, shared conditions and empty text.

## Rules mode limitations

Use short, self-contained English statements. The splitter can miss compound claims or detach a qualifier it doesn't recognize. It can't resolve exceptions across sentences, detect omitted facts, or reconcile conflicting policies. An exact match takes precedence.

“Helmets cost nothing” is a valid paraphrase of “Helmets are free” that this checker misses. I'd collect reviewer-labeled paraphrases paired with near misses such as “Helmets are free for members” and test small wording rules against both before expanding what counts as supported.

## Optional hybrid checker and Streamlit app

Use Python 3.12 for the tested setup. From the repository root on macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Choose **Compare**, edit the sample reply and select **Check claims**. Each row shows the two verdicts, reasons and source excerpts. Download JSON to keep the review. For a rules-only UI, installing Streamlit alone is enough.

Run a single comparison example in hybrid mode from the terminal:

```sh
python checker.py --semantic --reference 'Helmets are free.' --answer 'Helmets cost nothing.'
```

Or call `semantic.check_semantic(reference, answer)`. Inference runs locally on CPU. The first unresolved claim requires internet access to download roughly 670 MB of model files from Hugging Face. After caching both models, set `HF_HUB_OFFLINE=1` to prevent network checks. The original `checker.check` and default CLI still work with Python alone.

### How hybrid decisions work

1. Keep the original rules verdict for exact matches and direct contradictions.
2. For unresolved claims, [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) embeds the policy statements once per request and the claims in a batch. Retrieve up to three statements with cosine similarity of at least 0.38.
3. [DeBERTa NLI](https://huggingface.co/cross-encoder/nli-deberta-v3-small) reads each candidate as the premise and the claim as the hypothesis. A score of at least 0.85 for entailment or contradiction can change a verdict when quantities, recognized conditions, certainty markers and subjects of explicit bans agree. Neutral, uncertain or conflicting evidence leaves the claim unsupported.
4. Read the quoted text before relying on a decision. Both thresholds are heuristics. A high model score is not a calibrated probability. The checker can miss exceptions, retrieve the wrong passage or infer more than the policy says.

### Reproduce the comparison

```sh
python benchmark.py
RUN_MODELS=1 python -m unittest -v
```

The [benchmark](benchmark.py) prints each expected verdict alongside both predictions. A case passes only when the whole list matches in order. A false approval means a claim was marked supported when its label was unsupported or contradicted. The [optional integration tests](test_semantic.py) also exercise the Streamlit form and the helmet paraphrase. The default suite runs 12 tests and skips four integration tests. Set `RUN_MODELS=1` to run all 16.

### Observed results

Local CPU run with Python 3.12. The first set guided development. The second was written after adjusting the safeguards and was evaluated separately.

| Set | Rules, correct cases | Hybrid, correct cases | False approvals, rules / hybrid |
|---|---:|---:|---:|
| Development (21 claims) | 14/20 | 20/20 | 0 / 0 |
| Held out (10 claims) | 6/10 | 7/10 | 0 / 1 |

Hybrid recognized “Helmets cost nothing” and caught reversed prohibitions. On the held-out set it wrongly approved worldwide delivery from a nationwide policy, treated lunch as contradicting an included breakfast, and missed the paraphrase “Admission is complimentary” / “There is no entrance fee.”

These small, hand-written sets illustrate tradeoffs. They do not establish production accuracy. Keep Rules as the default and review model decisions. Next I would evaluate changes in scope (such as geographic coverage) on a larger independent set before allowing automatic approvals.
