"""Compare raw model predictions with the final SciAudit annotations."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.paper_loader import evidence_by_instance, load_cases
from src.validation import check_coverage, read_records, schema_validator


VERDICTS = ("warranted", "overclaimed", "contradicted", "insufficient")


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def score_records(gold, predictions, ids):
    confusion = {actual: Counter() for actual in VERDICTS}
    matched, predicted_count, gold_count = 0, 0, 0
    for instance_id in ids:
        actual, predicted = gold[instance_id], predictions[instance_id]
        confusion[actual["verdict"]][predicted["verdict"]] += 1
        gold_bids = set(actual["supporting_eids"])
        predicted_bids = set(predicted["predicted_eids"])
        matched += len(gold_bids & predicted_bids)
        predicted_count += len(predicted_bids)
        gold_count += len(gold_bids)

    per_class = {}
    correct = 0
    class_f1 = []
    for label in VERDICTS:
        tp = confusion[label][label]
        actual_count = sum(confusion[label].values())
        predicted_label_count = sum(counts[label] for counts in confusion.values())
        f1 = ratio(2 * tp, actual_count + predicted_label_count)
        per_class[label] = {
            "gold": actual_count,
            "predicted": predicted_label_count,
            "correct": tp,
            "errors": actual_count - tp,
            "f1": f1,
        }
        correct += tp
        if f1 is not None:
            class_f1.append(f1)

    return {
        "verdict": {
            "correct": correct,
            "total": len(ids),
            "accuracy": ratio(correct, len(ids)),
            "macro_f1": ratio(sum(class_f1), len(class_f1)),
            "per_class": per_class,
            "confusion_matrix": {
                actual: {label: counts[label] for label in VERDICTS}
                for actual, counts in confusion.items()
            },
        },
        "evidence": {
            "matched": matched,
            "predicted": predicted_count,
            "gold": gold_count,
            "precision": ratio(matched, predicted_count),
            "recall": ratio(matched, gold_count),
            "f1": ratio(2 * matched, predicted_count + gold_count),
        },
    }


def correction_stats(predictions, corrections):
    verdict_changes, evidence_changes, total_minutes = 0, 0, 0.0
    for instance_id, corrected in corrections.items():
        raw = predictions[instance_id]
        verdict_changes += raw["verdict"] != corrected["verdict"]
        evidence_changes += set(raw["predicted_eids"]) != set(corrected["supporting_eids"])
        total_minutes += corrected["human_minutes"]
    return {
        "total": len(corrections),
        "verdict_changes": verdict_changes,
        "evidence_changes": evidence_changes,
        "human_minutes_total": total_minutes,
        "human_minutes_per_claim": ratio(total_minutes, len(corrections)),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--pred", type=Path, action="append", required=True)
    parser.add_argument("--inputs", type=Path, default=ROOT / "data/submission/inputs.jsonl")
    parser.add_argument("--corrected", type=Path, action="append", help="One file per --pred, in the same order.")
    args = parser.parse_args(argv)
    if args.corrected is not None and len(args.corrected) != len(args.pred):
        parser.error("Pass one --corrected per --pred or omit --corrected.")

    try:
        cases = load_cases(args.inputs, ROOT)
        evidence = evidence_by_instance(cases)
        annotation_validator = schema_validator(ROOT, "annotation")
        prediction_validator = schema_validator(ROOT, "prediction")
        gold = read_records(args.gold, annotation_validator, evidence=evidence, evidence_field="supporting_eids")
        if not gold:
            raise ValueError(f"{args.gold} contains no annotations.")
        if any(row["method"] != "final" for row in gold.values()):
            raise ValueError(f"{args.gold}: expected final annotations")
        ids = set(gold)
        by_paper = {}
        for case in cases:
            record = case.record
            if record["instance_id"] in ids:
                by_paper.setdefault(record["paper_id"], []).append(record["instance_id"])

        comparisons = []
        for index, path in enumerate(args.pred):
            predictions = read_records(path, prediction_validator, evidence=evidence, evidence_field="predicted_eids")
            check_coverage(predictions, ids)
            result = {
                "predictions": str(path),
                "overall": score_records(gold, predictions, ids),
                "by_paper": {paper: score_records(gold, predictions, subset) for paper, subset in by_paper.items()},
            }
            if args.corrected is not None:
                corrections = read_records(
                    args.corrected[index], annotation_validator, evidence=evidence, evidence_field="supporting_eids",
                )
                check_coverage(corrections, ids)
                methods = {row["method"] for row in corrections.values()}
                if len(methods) != 1 or not methods <= {"llm_corrected", "agent_corrected"}:
                    raise ValueError(f"{args.corrected[index]}: expected corrected annotations")
                result["human_corrections"] = correction_stats(predictions, corrections)
            comparisons.append(result)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Scoring failed: {error}\n")
    print(json.dumps({"gold": str(args.gold), "comparisons": comparisons}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
