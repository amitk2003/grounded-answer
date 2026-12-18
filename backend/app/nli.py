"""Optional, lazy-loaded local NLI model. No network calls are made by default."""

from __future__ import annotations

import os
from functools import lru_cache


@lru_cache(maxsize=1)
def _load_pipeline():
    from transformers import pipeline

    model_name = os.getenv("NLI_MODEL", "cross-encoder/nli-deberta-v3-small")
    return pipeline("text-classification", model=model_name, tokenizer=model_name, top_k=None)


def predict_nli(premise: str, hypothesis: str) -> dict | None:
    """Return local NLI label and confidence, or None when disabled/unavailable."""
    if os.getenv("NLI_ENABLED", "false").lower() not in {"1", "true", "yes"}:
        return None
    try:
        predictions = _load_pipeline()({"text": premise, "text_pair": hypothesis}, truncation=True)
        labels = predictions[0] if predictions and isinstance(predictions[0], list) else predictions
        top = max(labels, key=lambda item: item["score"])
        raw_label = top["label"].lower()
        if "entail" in raw_label:
            label = "ENTAILMENT"
        elif "contrad" in raw_label:
            label = "CONTRADICTION"
        elif "neutral" in raw_label:
            label = "NEUTRAL"
        else:
            label = raw_label.upper()
        return {"label": label, "score": round(float(top["score"]), 4), "model": os.getenv("NLI_MODEL", "cross-encoder/nli-deberta-v3-small")}
    except Exception as exc:  # model extras/weights are optional and may not be installed
        return {"label": "UNAVAILABLE", "score": None, "detail": str(exc)[:240]}
