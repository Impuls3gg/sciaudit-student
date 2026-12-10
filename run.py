"""Run SciAudit inference from the command line."""

import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from jsonschema import ValidationError

from src.baseline import run_baseline
from src.paper_loader import load_cases


ROOT = Path(__file__).resolve().parent


def write_predictions(output, lines):
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False,
        ) as file:
            temporary_path = Path(file.name)
            file.writelines(line + "\n" for line in lines)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=["baseline"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("outputs/llm_raw.jsonl"))
    parser.add_argument("--log", type=Path, default=Path("logs/baseline.jsonl"))
    parser.add_argument("--context-tokens", type=int, default=8192)
    parser.add_argument("--max-new-tokens", type=int, default=384)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    if not 0 < args.max_new_tokens < args.context_tokens:
        parser.error("--context-tokens must be greater than a positive --max-new-tokens.")

    try:
        cases = load_cases(args.input, ROOT)
        output, log_path = args.output.resolve(), args.log.resolve()
        source_paths = {args.input.resolve(), *(case.paper_path for case in cases)}
        if output == log_path or {output, log_path} & source_paths:
            raise ValueError("The input, source papers, output and log need distinct paths.")
        schema = json.loads((ROOT / "schemas/prediction.schema.json").read_text(encoding="utf-8"))

        from src.local_llm import GENERATION_OPTIONS, MODEL_ID, MODEL_REVISION, Qwen3Local

        model = Qwen3Local(context_tokens=args.context_tokens)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("w", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps({
                "model": MODEL_ID,
                "revision": MODEL_REVISION,
                "generation_options": GENERATION_OPTIONS,
                "context_tokens": args.context_tokens,
                "max_new_tokens": args.max_new_tokens,
                "seed": args.seed,
            }) + "\n")
            predictions = run_baseline(
                model, cases, schema, log, max_new_tokens=args.max_new_tokens, seed=args.seed,
            )
        write_predictions(output, predictions)
    except (OSError, ValueError, RuntimeError, ImportError, ValidationError) as error:
        print(f"Baseline failed: {error}", file=sys.stderr)
        return 1

    print(f"Saved {len(predictions)}/{len(cases)} predictions to {output}. Log: {log_path}")
    return 0 if len(predictions) == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
