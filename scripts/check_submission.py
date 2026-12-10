"""Check the completeness and cross-file consistency of a SciAudit submission."""

import argparse
from collections import Counter
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.paper_loader import evidence_by_instance, load_cases
from src.validation import check_coverage, read_jsonl, read_records, schema_validator


RECORD_FILES = {
    "manual": ("annotation", "supporting_eids", "manual"),
    "llm_raw": ("prediction", "predicted_eids", None),
    "llm_corrected": ("annotation", "supporting_eids", "llm_corrected"),
    "agent_raw": ("prediction", "predicted_eids", None),
    "agent_corrected": ("annotation", "supporting_eids", "agent_corrected"),
    "reviews": ("review", "suggested_eids", None),
    "final_annotations": ("annotation", "supporting_eids", "final"),
}


def check_sources(path, paper_ids):
    seen = {}
    for location, row in read_jsonl(path):
        if not isinstance(row, dict):
            raise ValueError(f"{location}: expected a JSON object")
        for field in ("paper_id", "title", "source", "version"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{location}: expected a non-empty {field}")
        if not isinstance(row.get("authors"), list) or not row["authors"] or not all(
            isinstance(author, str) and author.strip() for author in row["authors"]
        ):
            raise ValueError(f"{location}: expected a non-empty list of authors")
        if type(row.get("year")) is not int:
            raise ValueError(f"{location}: expected an integer year")
        if row["paper_id"] in seen:
            raise ValueError(f"{location}: duplicate paper_id {row['paper_id']}")
        seen[row["paper_id"]] = row
    check_coverage(seen, paper_ids)


def check_review_links(data):
    reviews = data.get("reviews", {})
    manual = data.get("manual", {})
    finals = data.get("final_annotations", {})
    for instance_id, review in reviews.items():
        author, reviewer = review["author_id"], review["reviewer_id"]
        if author.casefold() == reviewer.casefold():
            yield f"{instance_id}: reviewer must differ from author"
        if instance_id in manual and author != manual[instance_id]["annotator_id"]:
            yield f"{instance_id}: review author_id does not match the manual annotation"
        if instance_id in finals:
            final = finals[instance_id]
            if final["annotator_id"] != author or final["reviewer_id"] != reviewer:
                yield f"{instance_id}: final annotation author or reviewer does not match the review"
            if not review["agreed"] and final["review_status"] != "resolved":
                yield f"{instance_id}: a disagreement requires review_status=resolved"


def check_corrections(data):
    for prefix in ("llm", "agent"):
        raw = data.get(f"{prefix}_raw", {})
        for instance_id, row in data.get(f"{prefix}_corrected", {}).items():
            if instance_id in raw:
                initial = raw[instance_id]
                changed = (
                    initial["verdict"] != row["verdict"]
                    or set(initial["predicted_eids"]) != set(row["supporting_eids"])
                )
                if changed and not row["changes_from_raw"]:
                    yield f"{prefix}_corrected.jsonl: {instance_id}: describe the changes_from_raw"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/submission")
    args = parser.parse_args(argv)
    findings = []
    try:
        cases = load_cases(args.data_dir / "inputs.jsonl", ROOT)
    except (OSError, ValueError) as error:
        parser.exit(1, f"inputs.jsonl: {error}\n")
    evidence = evidence_by_instance(cases)
    expected = set(evidence)
    paper_counts = Counter(case.record["paper_id"] for case in cases)
    print(f"inputs.jsonl: {len(expected)} claims across {len(paper_counts)} papers")
    for paper_id, count in paper_counts.items():
        if count < 6:
            findings.append(f"inputs.jsonl: {paper_id} has {count} claims; at least 6 are required")
    for case in cases:
        if not case.record["claim"].get("source_location", "").strip():
            findings.append(f"inputs.jsonl: {case.record['instance_id']}: missing claim.source_location")

    try:
        check_sources(args.data_dir / "paper_sources.jsonl", set(paper_counts))
        print(f"paper_sources.jsonl: {len(paper_counts)} sources")
    except (OSError, ValueError) as error:
        findings.append(f"paper_sources.jsonl: {error}")

    data = {}
    for name, (kind, evidence_field, method) in RECORD_FILES.items():
        filename = f"{name}.jsonl"
        try:
            records = read_records(
                args.data_dir / filename, schema_validator(ROOT, kind),
                evidence=evidence, evidence_field=evidence_field,
            )
            check_coverage(records, expected)
            data[name] = records
            print(f"{filename}: {len(records)} records")
        except (OSError, ValueError) as error:
            findings.append(f"{filename}: {error}")
            continue
        for instance_id, row in records.items():
            prefix = f"{filename}: {instance_id}"
            if method and row["method"] != method:
                findings.append(f"{prefix}: expected method={method}")
            if kind == "annotation" and not row["supporting_eids"] and row["verdict"] != "insufficient":
                findings.append(f"{prefix}: this verdict requires supporting_eids")
            if name == "manual" and row["changes_from_raw"]:
                findings.append(f"{prefix}: changes_from_raw must be empty")
            if name == "reviews" and not row["source_checked"]:
                findings.append(f"{prefix}: source_checked must be true for submission")
            if name == "final_annotations" and row["review_status"] not in {"agreed", "resolved"}:
                findings.append(f"{prefix}: expected review_status agreed or resolved")

    findings.extend(check_review_links(data))
    findings.extend(check_corrections(data))
    if findings:
        for finding in findings:
            print(f"Error: {finding}", file=sys.stderr)
        return 1
    print(f"Submission is complete ({len(expected)} claims).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
