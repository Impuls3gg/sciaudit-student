"""Load baseline inputs and their source papers from the project data."""

import json
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator


@dataclass(frozen=True)
class ClaimCase:
    record: dict
    paper: dict
    paper_path: Path


def load_cases(input_path, root):
    schemas = root / "schemas"
    input_validator = Draft202012Validator(
        json.loads((schemas / "claim_input.schema.json").read_text(encoding="utf-8"))
    )
    paper_validator = Draft202012Validator(
        json.loads((schemas / "paper.schema.json").read_text(encoding="utf-8"))
    )
    seen = set()
    papers = {}
    cases = []
    with input_path.open(encoding="utf-8-sig") as file:
        for line_num, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                input_validator.validate(record)
            except json.JSONDecodeError as error:
                raise ValueError(f"{input_path}:{line_num}: {error.msg}") from error
            instance_id = record["instance_id"]
            if instance_id in seen:
                raise ValueError(f"{input_path}:{line_num}: duplicate instance_id {instance_id}")
            seen.add(instance_id)

            path = (root / record["article_path"]).resolve()
            if path not in papers:
                paper = json.loads(path.read_text(encoding="utf-8-sig"))
                paper_validator.validate(paper)
                if len({block["bid"] for block in paper["blocks"]}) != len(paper["blocks"]):
                    raise ValueError(f"{path}: duplicate block IDs")
                papers[path] = paper
            if papers[path]["paper_id"] != record["paper_id"]:
                raise ValueError(f"{input_path}:{line_num}: paper_id does not match {path}")
            cases.append(ClaimCase(record, papers[path], path))

    if not cases:
        raise ValueError(f"{input_path} contains no claims.")
    return cases
