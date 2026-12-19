"""A small deterministic checker for answer claims against reference text."""

import argparse
import re
from dataclasses import dataclass


# A claim needs this fraction of its content words in a reference sentence
# before number and negation checks are considered.
OVERLAP_THRESHOLD = 0.6

NEGATION_WORDS = frozenset(
    {
        "not", "no", "never", "neither", "nor", "cannot", "can't", "couldn't",
        "couldnt", "didn't", "didnt", "doesn't", "doesnt", "don't", "dont",
        "hadn't", "hadnt", "hasn't", "hasnt", "haven't", "havent", "isn't",
        "isnt", "mustn't", "mustnt", "wasn't", "wasnt", "weren't", "werent",
        "won't", "wont", "wouldn't", "wouldnt", "shouldn't", "shouldnt",
        "ain't", "aint",
    }
)

NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
    "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18",
    "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40",
    "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80",
    "ninety": "90", "hundred": "100",
}

STOP_WORDS = frozenset(
    "a an the and or but if then of in on at to for from by with as is are was were "
    "be been being it this that these those he she they we you i my your their our "
    "who which what when where how do does did can could will would should may might "
    "must have has had about into over after before than also very more most some any "
    "all each every per".split()
)


@dataclass
class ClaimVerdict:
    claim: str
    verdict: str
    reference_sentence: str
    overlap: float


def split_sentences(text: str) -> list[str]:
    """Split text at sentence-ending punctuation; this does not split clauses."""
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]


def _tokens(text: str) -> list[str]:
    # Normalize curly apostrophes and keep contractions as individual tokens.
    text = text.replace(chr(0x2019), "'").replace(chr(0x2018), "'")
    normalized = text.lower()
    return re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:[.,]\d+)*", normalized)


def _is_negation_word(token: str) -> bool:
    return token in NEGATION_WORDS or token.endswith("n't")


def _stem(word: str) -> str:
    """Apply a deliberately light suffix stem for surface-form overlap."""
    for suffix in ("ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[:-len(suffix)]
    return word


def _is_number_token(token: str) -> bool:
    return bool(re.fullmatch(r"\d+(?:[.,]\d+)*", token))


def _content_words(text: str) -> list[str]:
    return [
        _stem(token)
        for token in _tokens(text)
        if not _is_number_token(token)
        and token not in STOP_WORDS
        and token not in NUMBER_WORDS
        and not _is_negation_word(token)
    ]


def _overlap(claim: str, reference_sentence: str) -> float:
    words = _content_words(claim)
    if not words:
        return 0.0
    reference_words = set(_content_words(reference_sentence))
    return sum(word in reference_words for word in words) / len(words)


def _numbers(text: str) -> set[str]:
    return {
        NUMBER_WORDS.get(token, token)
        for token in _tokens(text)
        if _is_number_token(token) or token in NUMBER_WORDS
    }


def _is_negated(text: str) -> bool:
    return any(_is_negation_word(token) for token in _tokens(text))


def check(reference: str, answer: str) -> list[ClaimVerdict]:
    """Return one deterministic verdict for each sentence-sized answer claim.

    Rule order: choose the reference sentence with the greatest content-word
    overlap. Below threshold is unsupported. At or above threshold, differing
    negation polarity is contradicted; then a claim number missing from that
    selected reference sentence is contradicted; otherwise it is supported.
    """
    references = split_sentences(reference)
    claims = split_sentences(answer)
    results = []
    for claim in claims:
        if references:
            best_reference = max(references, key=lambda sentence: _overlap(claim, sentence))
            score = _overlap(claim, best_reference)
        else:
            best_reference, score = "", 0.0

        if score < OVERLAP_THRESHOLD:
            verdict = "unsupported"
        elif _is_negated(claim) != _is_negated(best_reference):
            verdict = "contradicted"
        elif _numbers(claim) - _numbers(best_reference):
            verdict = "contradicted"
        else:
            verdict = "supported"

        results.append(ClaimVerdict(claim, verdict, best_reference, score))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, help="Reference policy text")
    parser.add_argument("--answer", required=True, help="AI answer to check")
    args = parser.parse_args()
    for result in check(args.reference, args.answer):
        print(f"{result.verdict}: {result.claim}")
        print(f"  overlap={result.overlap:.2f}; reference={result.reference_sentence!r}")


if __name__ == "__main__":
    main()
