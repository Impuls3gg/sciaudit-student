"""Single-pass claim verification with a fixed lexical context fallback."""

import json
import sys
from collections import Counter

from jsonschema import Draft202012Validator, ValidationError

from src.prompts import SYSTEM_PROMPT, messages_for
from src.retrieval import WORD_PATTERN
from src.validation import parse_prediction


def ranked_blocks(claim, blocks):
    query = set(WORD_PATTERN.findall(claim.casefold()))
    matches = [
        query.intersection(WORD_PATTERN.findall(block["text"].casefold()))
        for block in blocks
    ]
    frequencies = Counter(term for terms in matches for term in terms)
    weights = [
        sum(len(blocks) // frequencies[term] for term in terms)
        for terms in matches
    ]
    return sorted(range(len(blocks)), key=lambda index: -weights[index])


def select_context(model, case, schema_prompt, max_new_tokens):
    budget = model.context_tokens - max_new_tokens
    blocks = case.paper["blocks"]
    messages = messages_for(case.record, case.paper, schema_prompt)
    tokens = model.prompt_token_count(messages)
    if tokens <= budget:
        return messages, blocks, tokens, "full_article"

    selected = []
    for index in ranked_blocks(case.record["claim"]["text"], blocks):
        candidate = sorted([*selected, index])
        candidate_blocks = [blocks[position] for position in candidate]
        candidate_messages = messages_for(
            case.record, {**case.paper, "blocks": candidate_blocks}, schema_prompt,
        )
        candidate_tokens = model.prompt_token_count(candidate_messages)
        if candidate_tokens <= budget:
            selected = candidate
            messages, tokens = candidate_messages, candidate_tokens
        elif selected:
            break
    if not selected:
        raise ValueError("No article block fits the prompt token budget.")
    return messages, [blocks[index] for index in selected], tokens, "lexical_overlap"


def run_baseline(model, cases, prediction_schema, log, *, max_new_tokens, seed):
    validator = Draft202012Validator(prediction_schema)
    prompt = SYSTEM_PROMPT + json.dumps(prediction_schema, ensure_ascii=False)
    predictions = []
    for case in cases:
        instance_id = case.record["instance_id"]
        event = {"instance_id": instance_id, "paper_id": case.record["paper_id"], "raw_response": None}
        try:
            messages, blocks, tokens, strategy = select_context(
                model, case, prompt, max_new_tokens,
            )
            event.update(
                selection=strategy,
                prompt_tokens=tokens,
                context_bids=[block["bid"] for block in blocks],
            )
            raw = model.generate(messages, max_new_tokens=max_new_tokens, seed=seed)
            event["raw_response"] = raw
            known_bids = {block["bid"] for block in case.paper["blocks"]}
            prediction = parse_prediction(raw, validator, instance_id, known_bids)
            predictions.append(json.dumps(prediction, ensure_ascii=False, allow_nan=False))
            event["status"] = "ok"
        except (RuntimeError, ValueError, ValidationError) as error:
            details = error.message if isinstance(error, ValidationError) else str(error)
            event.update(status="error", error=details)
            print(f"{instance_id}: {details}", file=sys.stderr)
        log.write(json.dumps(event, ensure_ascii=False) + "\n")
        log.flush()
    return predictions
