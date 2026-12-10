"""Validate an article or a JSONL file against the SciAudit schemas."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.paper_loader import evidence_by_instance, load_cases, load_paper
from src.validation import SCHEMAS, read_records, schema_validator


EVIDENCE_FIELDS = {
    "prediction": "predicted_eids",
    "annotation": "supporting_eids",
    "review": "suggested_eids",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=SCHEMAS, required=True)
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, default=ROOT / "data/submission/inputs.jsonl")
    args = parser.parse_args(argv)
    try:
        if args.kind == "paper":
            paper = load_paper(args.path, schema_validator(ROOT, "paper"))
            print(f"{args.path}: valid paper ({len(paper['blocks'])} blocks)")
            return 0
        if args.kind == "input":
            count = len(load_cases(args.path, ROOT))
        else:
            evidence = evidence_by_instance(load_cases(args.inputs, ROOT))
            records = read_records(
                args.path, schema_validator(ROOT, args.kind),
                evidence=evidence, evidence_field=EVIDENCE_FIELDS[args.kind],
            )
            if not records:
                raise ValueError(f"{args.path} contains no records.")
            if args.kind == "review":
                for instance_id, row in records.items():
                    if row["author_id"].casefold() == row["reviewer_id"].casefold():
                        raise ValueError(f"{args.path}: {instance_id}: reviewer must differ from author.")
            count = len(records)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Validation failed: {error}\n")
    print(f"{args.path}: {count} valid {args.kind} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
