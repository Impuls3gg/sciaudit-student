"""Validate per-paper manual annotations and assemble the submission files."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SUBMISSION = ROOT / "data" / "submission"


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                location = f"{path.relative_to(ROOT)}:{line_number}"
                try:
                    yield location, json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(f"{location}: {error.msg}") from error


def validator(schema_name):
    path = ROOT / "schemas" / schema_name
    return Draft202012Validator(json.loads(path.read_text(encoding="utf-8")))


def validate(schema, row, location):
    error = next(schema.iter_errors(row), None)
    if error is not None:
        raise ValueError(f"{location}: {error.json_path}: {error.message}")


def read_records(path, schema):
    records = {}
    for location, row in read_jsonl(path):
        validate(schema, row, location)
        instance_id = row["instance_id"]
        if instance_id in records:
            raise ValueError(f"{location}: duplicate instance_id {instance_id}")
        records[instance_id] = (location, row)
    return records


def collect_paper(paper_id, input_schema, manual_schema, paper_schema):
    directory = ROOT / "data" / "annotations" / paper_id
    inputs = read_records(directory / "inputs.jsonl", input_schema)
    manual = read_records(directory / "manual.jsonl", manual_schema)
    article_path = f"data/papers/{paper_id}.json"

    for instance_id, (location, row) in inputs.items():
        if row["paper_id"] != paper_id or not instance_id.startswith(f"{paper_id}_"):
            raise ValueError(f"{location}: expected article and instance_id prefix {paper_id}")
        if row["article_path"] != article_path:
            raise ValueError(f"{location}: expected article_path {article_path}")
        if not row["claim"].get("source_location", "").strip():
            raise ValueError(f"{location}: specify the original claim location")

    bids = set()
    if inputs:
        article = json.loads((ROOT / article_path).read_text(encoding="utf-8-sig"))
        validate(paper_schema, article, article_path)
        if article["paper_id"] != paper_id:
            raise ValueError(f"{article_path}: expected paper_id {paper_id}")
        bids = {block["bid"] for block in article["blocks"]}
        if len(bids) != len(article["blocks"]):
            raise ValueError(f"{article_path}: duplicate bid values")

    for instance_id, (location, row) in manual.items():
        if instance_id not in inputs:
            raise ValueError(f"{location}: no matching input for {instance_id}")
        if row["method"] != "manual" or row["changes_from_raw"]:
            raise ValueError(f"{location}: expected method=manual and empty changes_from_raw")
        unknown = set(row["supporting_eids"]) - bids
        if unknown:
            raise ValueError(f"{location}: unknown bid values: {', '.join(sorted(unknown))}")
        if not row["supporting_eids"] and row["verdict"] != "insufficient":
            raise ValueError(f"{location}: this verdict requires supporting_eids")

    return inputs, manual


def write_jsonl(path, rows):
    content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        file.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--paper", help="Validate only this paper's draft")
    mode.add_argument("--write", action="store_true", help="Regenerate both submission files")
    args = parser.parse_args()

    try:
        paper_ids = [row["paper_id"] for _, row in read_jsonl(SUBMISSION / "paper_sources.jsonl")]
        if len(paper_ids) != len(set(paper_ids)):
            raise ValueError("Duplicate paper_id in paper_sources.jsonl")
        if args.paper and args.paper not in paper_ids:
            raise ValueError(f"Unknown paper_id: {args.paper}")

        input_schema = validator("claim_input.schema.json")
        manual_schema = validator("student_annotation.schema.json")
        paper_schema = validator("paper.schema.json")
        all_inputs, all_manual = [], []
        for paper_id in [args.paper] if args.paper else paper_ids:
            inputs, manual = collect_paper(paper_id, input_schema, manual_schema, paper_schema)
            print(f"{paper_id}: {len(inputs)} claims, {len(manual)} manual annotations")
            missing = inputs.keys() - manual.keys()
            if args.write and missing:
                raise ValueError(f"{paper_id}: missing manual annotations for {', '.join(sorted(missing))}")
            all_inputs.extend(row for _, row in inputs.values())
            all_manual.extend(manual[key][1] for key in inputs if key in manual)

        if args.write:
            write_jsonl(SUBMISSION / "inputs.jsonl", all_inputs)
            write_jsonl(SUBMISSION / "manual.jsonl", all_manual)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
