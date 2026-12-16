"""Load a reproducible CPU logistic-regression model exported as simple JSON."""
import json
import math
import os
from pathlib import Path

FEATURES = ("surface_texture", "edge_irregularity", "color_variance")

class ModelNotReady(RuntimeError):
    pass

def load_model():
    path = Path(os.getenv("MODEL_PATH", "artifacts/model.json"))
    try:
        model = json.loads(path.read_text())
        weights = model["weights"]
        coefficients = [model["intercept"], *weights]
        if (model["feature_names"] != list(FEATURES) or not isinstance(weights, list) or
                len(weights) != len(FEATURES) or
                not all(isinstance(value, (int, float)) and not isinstance(value, bool) and
                        math.isfinite(value) for value in coefficients) or
                not all(isinstance(model[key], str) and model[key] for key in ("version", "dataset_sha256"))):
            raise ValueError("invalid model schema")
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ModelNotReady("Model artifact unavailable or invalid") from exc
    return model

def predict(signals):
    model = load_model()
    logit = model["intercept"] + sum(w * float(getattr(signals, f)) for f, w in zip(FEATURES, model["weights"]))
    prob = 1 / (1 + math.exp(-max(-80, min(80, logit))))
    return {"defect_probability": round(prob, 6), "triage": "manual_review_priority" if prob >= 0.5 else "routine_manual_review",
            "model_version": model["version"], "dataset_sha256": model["dataset_sha256"]}
