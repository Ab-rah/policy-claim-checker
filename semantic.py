"""Optional second pass. Model imports are deferred until an unresolved claim."""
import re
from functools import lru_cache

from checker import check, normalize, statements

EMBED = "sentence-transformers/all-MiniLM-L6-v2"
NLI = "cross-encoder/nli-deberta-v3-small"
MIN_SIMILARITY = 0.38
MIN_SCORE = 0.85
QUANTITY = re.compile(r"[$£€]?\d+(?:[.,]\d+)*(?:%|\s*(?:business )?(?:hours?|days?|weeks?|months?|years?|minutes?)\b)?")
LIMIT = re.compile(r"\b(?:if|when|unless|except|only|provided|requires?|required|with|without|subject to|up to|at least|at most)\b")


def restriction(text):
    """Preserve the wording of a condition, even at the cost of some recall."""
    match = LIMIT.search(text)
    return text[match.start():] if match else ""


MODAL = re.compile(r"\b(?:may|might|possibly|sometimes|usually|always|guaranteed)\b")


# NLI may broaden bans from one group to a larger one (pets -> animals).
BAN = re.compile(r"^(.+?) (?:is|are) (?:prohibited|banned|forbidden|not allowed|not permitted)\b")


def compatible(rule, claim):
    a, b = normalize(rule), normalize(claim)
    ban_a, ban_b = BAN.match(a), BAN.match(b)
    if ban_a and ban_b and ban_a[1] != ban_b[1]:
        return False
    return (QUANTITY.findall(a) == QUANTITY.findall(b)
            and MODAL.findall(a) == MODAL.findall(b)
            and restriction(a) == restriction(b))


class Models:
    def __init__(self):
        import torch
        from sentence_transformers import SentenceTransformer
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.encoder = SentenceTransformer(
            EMBED, revision="c9745ed1d9f207416be6d2e6f8de32d1f16199bf", device="cpu"
        )
        revision = "fa2804872c3b4bd748f38c0185cc85775361e735"
        self.tokenizer = AutoTokenizer.from_pretrained(NLI, revision=revision)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            NLI, revision=revision, use_safetensors=True
        ).eval()
        self.torch = torch

    def encode(self, texts):
        return self.encoder.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)

    def infer(self, pairs):
        # Never truncate a qualifier at the end of a long statement.
        tokens = self.tokenizer(pairs, padding=True, return_tensors="pt")
        if tokens["input_ids"].shape[1] > self.model.config.max_position_embeddings:
            return []
        with self.torch.inference_mode():
            probs = self.model(**tokens).logits.softmax(dim=-1)
        return [(self.model.config.id2label[int(row.argmax())].lower(), float(row.max()))
                for row in probs]


@lru_cache(maxsize=1)
def models():
    return Models()


def verify(record, candidates, engine):
    if not candidates:
        return
    pairs = [(rule, record["claim"]) for rule in candidates]
    scores = engine.infer(pairs)
    record["policy_text"] = candidates[0]
    if not scores:
        record["reason"] = "Passage exceeds model limit. Review manually."
        return
    decisions = {}
    record["reason"] = "Related passage found, but no decisive inference."
    for (rule, claim), (label, score) in zip(pairs, scores):
        if label == "neutral" or score < MIN_SCORE:
            continue
        if not compatible(rule, claim):
            record["reason"] = "Scope, quantity, certainty or condition differs. Review manually."
            continue
        if label in ("entailment", "contradiction"):
            decisions.setdefault(label, (rule, score))
    if len(decisions) > 1:
        record["reason"] = "Retrieved passages disagree. Review manually."
    elif decisions:
        label, (rule, score) = decisions.popitem()
        verdict = "supported" if label == "entailment" else "contradicted"
        record.update(verdict=verdict, policy_text=rule,
                      reason=f"NLI predicts {label} (model score {score:.3f}).")


def check_semantic(reference, answer, *, engine=None):
    records = check(reference, answer)
    rules = tuple(dict.fromkeys(statements(reference)))
    pending = [r for r in records if r["verdict"] == "unsupported"]
    if not rules or not pending:
        return records
    engine = engine or models()
    vectors = engine.encode(rules)
    queries = engine.encode([r["claim"] for r in pending])
    for record, query in zip(pending, queries):
        similarities = vectors @ query
        indices = (-similarities).argsort()[:3]
        candidates = [rules[i] for i in indices if similarities[i] >= MIN_SIMILARITY]
        verify(record, candidates, engine)
    return records
