"""Run SciAudit inference from the command line."""

import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from jsonschema import ValidationError

from src.agent import DEFAULT_TOP_K, run_agent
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
    parser.add_argument("--method", choices=["baseline", "agent"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--context-tokens", type=int, default=8192)
    parser.add_argument("--max-new-tokens", type=int, default=384)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--agent-top-k", type=int, default=DEFAULT_TOP_K)
    args = parser.parse_args(argv)
    if not 0 < args.max_new_tokens < args.context_tokens:
        parser.error("--context-tokens must be greater than a positive --max-new-tokens.")
    if args.method == "agent" and args.agent_top_k <= 0:
        parser.error("--agent-top-k must be positive.")

    try:
        cases = load_cases(args.input, ROOT)
        default_output = "agent_raw.jsonl" if args.method == "agent" else "llm_raw.jsonl"
        output = (args.output or Path("outputs") / default_output).resolve()
        log_path = (args.log or Path("logs") / f"{args.method}.jsonl").resolve()
        source_paths = {args.input.resolve(), *(case.paper_path for case in cases)}
        if output == log_path or {output, log_path} & source_paths:
            raise ValueError("The input, source papers, output and log need distinct paths.")
        schema = json.loads((ROOT / "schemas/prediction.schema.json").read_text(encoding="utf-8"))

        from src.local_llm import GENERATION_OPTIONS, MODEL_ID, MODEL_REVISION, Qwen3Local

        model = Qwen3Local(context_tokens=args.context_tokens)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        settings = {
            "model": MODEL_ID,
            "revision": MODEL_REVISION,
            "generation_options": GENERATION_OPTIONS,
            "context_tokens": args.context_tokens,
            "max_new_tokens": args.max_new_tokens,
            "seed": args.seed,
        }
        with log_path.open("w", encoding="utf-8", newline="\n") as log:
            runner = run_baseline
            options = {"max_new_tokens": args.max_new_tokens, "seed": args.seed}
            if args.method == "agent":
                runner = run_agent
                options["top_k"] = args.agent_top_k
                settings.update(retrieval="bm25", top_k=args.agent_top_k)
            log.write(json.dumps(settings) + "\n")
            predictions = runner(model, cases, schema, log, **options)
        write_predictions(output, predictions)
    except (OSError, ValueError, RuntimeError, ImportError, ValidationError) as error:
        print(f"{args.method} failed: {error}", file=sys.stderr)
        return 1

    print(f"Saved {len(predictions)}/{len(cases)} predictions to {output}. Log: {log_path}")
    return 0 if len(predictions) == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
