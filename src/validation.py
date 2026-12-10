"""Validate structured project data and references to article blocks."""

import json

from jsonschema import Draft202012Validator


SCHEMAS = {
    "paper": "paper.schema.json",
    "input": "claim_input.schema.json",
    "prediction": "prediction.schema.json",
    "annotation": "student_annotation.schema.json",
    "review": "review.schema.json",
}


def reject_nonfinite(value):
    raise ValueError(f"{value} is not valid JSON.")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject_nonfinite)


def schema_validator(root, kind):
    return Draft202012Validator(read_json(root / "schemas" / SCHEMAS[kind]))


def check_bids(bids, known_bids):
    unknown = set(bids) - known_bids
    if unknown:
        raise ValueError(f"Unknown evidence block IDs: {', '.join(sorted(unknown))}")


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                location = f"{path}:{line_number}"
                try:
                    yield location, json.loads(line, parse_constant=reject_nonfinite)
                except ValueError as error:
                    raise ValueError(f"{location}: {error}") from error


def read_records(path, validator, *, evidence=None, evidence_field=None):
    records = {}
    for location, row in read_jsonl(path):
        error = next(validator.iter_errors(row), None)
        if error is not None:
            raise ValueError(f"{location}: {error.json_path}: {error.message}")
        instance_id = row["instance_id"]
        if instance_id in records:
            raise ValueError(f"{location}: duplicate instance_id {instance_id}")
        if evidence is not None:
            if instance_id not in evidence:
                raise ValueError(f"{location}: unknown instance_id {instance_id}")
            try:
                check_bids(row.get(evidence_field, []), evidence[instance_id])
            except ValueError as exc:
                raise ValueError(f"{location}: {exc}") from exc
        records[instance_id] = row
    return records


def check_coverage(records, expected):
    missing = expected - records.keys()
    extra = records.keys() - expected
    if missing or extra:
        problems = []
        if missing:
            problems.append(f"missing ({len(missing)}): {', '.join(sorted(missing))}")
        if extra:
            problems.append(f"unexpected ({len(extra)}): {', '.join(sorted(extra))}")
        raise ValueError("; ".join(problems))


def parse_prediction(raw, validator, instance_id, known_bids):
    prediction = json.loads(raw, parse_constant=reject_nonfinite)
    validator.validate(prediction)
    if prediction["instance_id"] != instance_id:
        raise ValueError("Model returned a different instance_id.")
    check_bids(prediction["predicted_eids"], known_bids)
    return prediction
