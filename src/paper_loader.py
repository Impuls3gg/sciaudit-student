"""Load baseline inputs and their source papers from the project data."""

from dataclasses import dataclass
from pathlib import Path

from src.validation import read_json, read_records, schema_validator


@dataclass(frozen=True)
class ClaimCase:
    record: dict
    paper: dict
    paper_path: Path


def load_paper(path, validator):
    paper = read_json(path)
    error = next(validator.iter_errors(paper), None)
    if error is not None:
        raise ValueError(f"{path}: {error.json_path}: {error.message}")
    if len({block["bid"] for block in paper["blocks"]}) != len(paper["blocks"]):
        raise ValueError(f"{path}: duplicate block IDs")
    return paper


def load_cases(input_path, root):
    records = read_records(input_path, schema_validator(root, "input"))
    paper_validator = schema_validator(root, "paper")
    papers = {}
    cases = []
    for instance_id, record in records.items():
        path = (root / record["article_path"]).resolve()
        if path not in papers:
            papers[path] = load_paper(path, paper_validator)
        if papers[path]["paper_id"] != record["paper_id"]:
            raise ValueError(f"{input_path}: {instance_id}: paper_id does not match {path}")
        cases.append(ClaimCase(record, papers[path], path))

    if not cases:
        raise ValueError(f"{input_path} contains no claims.")
    return cases


def evidence_by_instance(cases):
    bids = {}
    result = {}
    for case in cases:
        if case.paper_path not in bids:
            bids[case.paper_path] = {block["bid"] for block in case.paper["blocks"]}
        result[case.record["instance_id"]] = bids[case.paper_path]
    return result
