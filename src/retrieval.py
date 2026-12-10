"""Deterministic BM25 evidence retrieval over the blocks of one article."""

import re
from collections import Counter
from math import log1p


WORD_PATTERN = re.compile(r"\w+(?:[.-]\w+)*")
K1 = 1.2
B = 0.75


def rank_evidence(claim, blocks, *, top_k):
    terms = sorted(set(WORD_PATTERN.findall(claim.casefold())))
    counts = [
        Counter(WORD_PATTERN.findall(" ".join(
            block.get(field, "") for field in ("section", "label", "text")
        ).casefold()))
        for block in blocks
    ]
    lengths = [sum(count.values()) for count in counts]
    average_length = sum(lengths) / len(blocks) or 1.0
    document_frequencies = Counter(term for count in counts for term in terms if term in count)
    idf = {
        term: log1p((len(blocks) - frequency + 0.5) / (frequency + 0.5))
        for term, frequency in document_frequencies.items()
    }
    ranked = []
    for index, (count, length) in enumerate(zip(counts, lengths, strict=True)):
        normalization = K1 * (1 - B + B * length / average_length)
        score = sum(
            idf[term] * count[term] * (K1 + 1) / (count[term] + normalization)
            for term in terms if term in count
        )
        ranked.append((index, score))
    return sorted(ranked, key=lambda item: -item[1])[:top_k]
