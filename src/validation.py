"""Validate model predictions while preserving the original response in logs."""

import json


def reject_nonfinite(value):
    raise ValueError(f"{value} is not valid JSON.")


def parse_prediction(raw, validator, instance_id, known_bids):
    prediction = json.loads(raw, parse_constant=reject_nonfinite)
    validator.validate(prediction)
    if prediction["instance_id"] != instance_id:
        raise ValueError("Model returned a different instance_id.")
    unknown = set(prediction["predicted_eids"]) - known_bids
    if unknown:
        raise ValueError(f"Unknown evidence block IDs: {', '.join(sorted(unknown))}")
    return prediction
