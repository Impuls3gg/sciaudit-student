"""Compare paired robustness runs with their original inputs and agreed labels."""

import argparse
import json
from pathlib import Path
from statistics import mean


def read(path):
    with path.open(encoding="utf-8-sig") as file:
        return [json.loads(line) for line in file if line.strip()]


def indexed(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate values for {key}")
    return result


def measure(manifest, predictions, gold):
    result = []
    for row in manifest:
        source_id = row["source_instance_id"]
        variant_id = row["variant_instance_id"]
        reference = gold[source_id]
        source = predictions[source_id]
        variant = predictions[variant_id]
        initial = set(source["predicted_eids"])
        changed = set(variant["predicted_eids"])
        union = initial | changed
        result.append({
            "source": source_id,
            "variant": variant_id,
            "transformation": row["transformation"],
            "gold": reference["verdict"],
            "gold_eids": reference["supporting_eids"],
            "source_verdict": source["verdict"],
            "variant_verdict": variant["verdict"],
            "source_eids": source["predicted_eids"],
            "variant_eids": variant["predicted_eids"],
            "same_verdict": source["verdict"] == variant["verdict"],
            "same_evidence": initial == changed,
            "evidence_jaccard": len(initial & changed) / len(union) if union else 1.0,
            "source_correct": source["verdict"] == reference["verdict"],
            "variant_correct": variant["verdict"] == reference["verdict"],
            "source_rationale": source["rationale_short"],
            "variant_rationale": variant["rationale_short"],
        })
    summary = {}
    for label in sorted({row["transformation"] for row in result}):
        items = [row for row in result if row["transformation"] == label]
        summary[label] = {
            "pairs": len(items),
            "same_verdict": sum(row["same_verdict"] for row in items),
            "same_evidence": sum(row["same_evidence"] for row in items),
            "mean_evidence_jaccard": mean(row["evidence_jaccard"] for row in items),
            "correct_original": sum(row["source_correct"] for row in items),
            "correct_variant": sum(row["variant_correct"] for row in items),
            "evidence_original": evidence_against_gold(items, "source_eids"),
            "evidence_variant": evidence_against_gold(items, "variant_eids"),
        }
    return {"by_transformation": summary, "cases": result}


def evidence_against_gold(items, field):
    matched = sum(len(set(row[field]) & set(row["gold_eids"])) for row in items)
    predicted = sum(len(set(row[field])) for row in items)
    expected = sum(len(set(row["gold_eids"])) for row in items)
    return {"matched": matched, "predicted": predicted, "gold": expected,
            "precision": matched / predicted if predicted else None,
            "recall": matched / expected if expected else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--gold", type=Path, required=True)
    args = parser.parse_args()
    manifest = read(args.manifest)
    originals = {row["source_instance_id"] for row in manifest}
    variants = set(indexed(manifest, "variant_instance_id"))
    if len(originals) < 8 or originals & variants:
        parser.error("Expected at least eight originals and distinct variant IDs.")
    if any(row.get("semantic_equivalence_checked") is not True or not row.get("checked_by")
           for row in manifest):
        parser.error("Every pair needs a confirmed reviewer in the manifest.")
    expected = {(key, transformation) for key in originals
                for transformation in ("claim_paraphrase", "article_formatting")}
    actual = {(row["source_instance_id"], row["transformation"]) for row in manifest}
    if actual != expected or len(manifest) != len(expected):
        parser.error("Expected exactly one paraphrase and one formatting variant per original.")
    predictions = indexed(read(args.pred), "instance_id")
    gold = indexed(read(args.gold), "instance_id")
    if predictions.keys() != originals | variants:
        parser.error("Predictions must cover exactly the original and variant IDs in the manifest.")
    if not originals <= gold.keys():
        parser.error("The agreed labels are missing an original claim.")
    print(json.dumps(measure(manifest, predictions, gold), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
