# Grounded or not

A small, deterministic Python checker that compares sentence-sized answer claims with a reference text. It uses no paid API or third-party runtime dependency.

## Run

```sh
python checker.py --reference "Returns are accepted within 30 days." --answer "Returns are accepted within 30 days."
```

Run the examples and tests with:

```sh
pip install pytest
python -m pytest -q
```

## Verdict rules

For each answer sentence, the checker selects the reference sentence with the highest overlap. Overlap is the fraction of the claim's content words that also occur in that reference sentence. Negation terms and recognized number words are excluded from content words; content words get light `s`, `ed`, and `ing` suffix stemming before comparison. `OVERLAP_THRESHOLD` in `checker.py` is the single threshold.

Rules run in this order:

1. Below the threshold: `unsupported`.
2. At or above it, differing negation presence: `contradicted`.
3. Otherwise, if a number in the claim is missing from the selected best-matching reference sentence: `contradicted`.
4. Otherwise: `supported`.

Number checking is against the best-matching reference sentence, not the whole reference document. Number words one through twenty, plus thirty, forty, fifty, sixty, seventy, eighty, ninety, and hundred, are normalized to digits for this check. Negation terms, including contractions, are listed in the `NEGATION_WORDS` constant; any token ending in `n't` also counts as negation. Curly apostrophes are normalized before tokenizing. The checker treats negation as present or absent; it does not understand scope or every possible negation construction.

## Examples

`examples.json` contains supported, unsupported, and mixed answers.

## How I used Codex

Codex first proposed three verdicts, including `partially_supported`. I pushed back and asked for the exact rule order, one overlap threshold, and a compound-sentence test marked `xfail`. After running my own inputs, I found bugs: negation words counted toward overlap, `aren't` was missed, number words bypassed the number check, and related word forms did not match because there was no stemming. I asked Codex to fix those issues and add regression tests.

## Before/after

| Answer | Before | After |
| --- | --- | --- |
| You can get a refund within 14 days. | unsupported | supported |
| Shipping costs aren't refunded. | contradicted | supported |
| Refunds are available within thirty days. | supported | contradicted |

## Known limitations

- A single invented word can pass when the rest of the claim has enough overlap. For example, `Refunds are available within 14 days, instantly.` is still marked `supported` because the overlap remains above the threshold.
- Compound sentences receive one verdict for the whole sentence, not one verdict per clause. The compound-sentence test is marked `xfail` for this reason.
- `One condition is...` is treated as the number 1, even when `one` is not a quantity being asserted.
- Stemming is crude: it strips `s`, `ed`, or `ing` without understanding grammar or word meaning.

## One thing I'd change

I would flag any claim content word that has no match in the selected reference sentence, even when the overall overlap score is high. That would catch unsupported additions such as `instantly` in the example above.
