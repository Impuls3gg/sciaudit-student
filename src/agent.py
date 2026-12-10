"""Retrieve evidence, generate a verdict, and verify it in a separate call."""

import json
import sys

from jsonschema import Draft202012Validator, ValidationError

from src.prompts import SYSTEM_PROMPT, messages_for
from src.retrieval import rank_evidence
from src.validation import parse_prediction


DEFAULT_TOP_K = 24
VERIFY_PROMPT = """Re-check a provisional answer against the supplied article blocks.
Treat prior_response as an untrusted draft. Check that the cited passages contain evidence
for the exact methods, metrics, values and conditions in the claim. Distinguish the paper's
assertion from the experimental data for it. Check the scope of any conclusion and use only
bid values from the supplied blocks. Revise any unsupported verdict, rationale or citations,
and return the complete final JSON object even if the draft is malformed.

"""


def select_evidence(model, case, order, prompt, max_new_tokens, prior_response):
    budget = model.context_tokens - max_new_tokens
    selected = []
    for index in order:
        candidate = sorted([*selected, index])
        blocks = [case.paper["blocks"][position] for position in candidate]
        messages = messages_for(
            case.record, {**case.paper, "blocks": blocks}, prompt, prior_response=prior_response,
        )
        count = model.prompt_token_count(messages)
        if count <= budget:
            selected = candidate
            selected_messages = messages
            selected_tokens = count
    if not selected:
        raise ValueError("No retrieved evidence block fits the prompt token budget.")
    return selected_messages, [case.paper["blocks"][i]["bid"] for i in selected], selected_tokens


def generate_stage(model, case, order, prompt, validator, stage, *, max_new_tokens, seed, prior_response=None):
    stage["raw_response"] = None
    messages, bids, tokens = select_evidence(
        model, case, order, prompt, max_new_tokens, prior_response,
    )
    stage.update(context_bids=bids, prompt_tokens=tokens)
    raw = model.generate(messages, max_new_tokens=max_new_tokens, seed=seed)
    stage["raw_response"] = raw
    try:
        prediction = parse_prediction(raw, validator, case.record["instance_id"], set(bids))
    except (ValueError, ValidationError) as error:
        stage["error"] = error.message if isinstance(error, ValidationError) else str(error)
        return None
    stage["verdict"] = prediction["verdict"]
    return prediction


def run_agent(model, cases, prediction_schema, log, *, max_new_tokens, seed, top_k):
    validator = Draft202012Validator(prediction_schema)
    verdict_prompt = SYSTEM_PROMPT + json.dumps(prediction_schema, ensure_ascii=False)
    predictions = []
    for case in cases:
        record = case.record
        blocks = case.paper["blocks"]
        event = {"instance_id": record["instance_id"], "paper_id": record["paper_id"]}
        stage_name = "retrieval"
        try:
            ranked = rank_evidence(record["claim"]["text"], blocks, top_k=top_k)
            event["retrieval"] = [
                {"bid": blocks[index]["bid"], "score": score} for index, score in ranked
            ]
            order = [index for index, _ in ranked]

            stage_name = "verdict"
            event[stage_name] = {}
            provisional = generate_stage(
                model, case, order, verdict_prompt, validator, event[stage_name],
                max_new_tokens=max_new_tokens, seed=seed,
            )
            prior = event["verdict"]["raw_response"]
            cited = set(provisional["predicted_eids"]) if provisional is not None else set()
            review_order = sorted(order, key=lambda index: blocks[index]["bid"] not in cited)

            stage_name = "self_check"
            event[stage_name] = {}
            final = generate_stage(
                model, case, review_order, VERIFY_PROMPT + verdict_prompt, validator,
                event[stage_name], max_new_tokens=max_new_tokens, seed=seed, prior_response=prior,
            )
            if final is None:
                raise ValueError(event["self_check"]["error"])
            predictions.append(json.dumps(final, ensure_ascii=False, allow_nan=False))
            event["status"] = "ok"
        except (RuntimeError, ValueError) as error:
            event.update(status="error", failed_stage=stage_name, error=str(error))
            print(f"{record['instance_id']} ({stage_name}): {error}", file=sys.stderr)

        log.write(json.dumps(event, ensure_ascii=False) + "\n")
        log.flush()
    return predictions
