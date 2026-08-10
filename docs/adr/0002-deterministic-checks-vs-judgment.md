# ADR-0002: Deterministic checks in Python, judgment in the mode reference

Date: 2026-08-10

## Status

Accepted

## Context

This feature was specified elsewhere and arrived here as a handoff. The original product specification — recorded as 60 user stories with the output contract and preservation rules — lived at `critiquing-articles/docs/superpowers/specs/2026-08-06-slide-de-ai-mode-design.md` and was already missing when implementation began; it was not recovered. The handoff preserved 25 source-grounded stories, and those are what the mode reference encodes. `skill/references/mode-slide-de-ai.md` is therefore the authority for this mode's behavior, not any upstream document.

The feature belongs in this repository rather than `critiquing-articles` because its dominant domain is a HackMD deck — `---` sections, `----` slides, terminal `note:` blocks, converter-ready output. The article-critique skill is calibrated for long-form prose and should not carry a second presentation grammar.

The `簡報去 AI 味` mode has two kinds of rule, and they behave very differently under automation.

Some are judgments. Whether 「你帶走」 is translated filler or a quotation being reported, whether 「三個限制」 is a useful fragment or a padded one, whether a slide's register matches its audience — these depend on what the line is *doing*, and a phrase blacklist gets them wrong in both directions. That was the founding observation of the feature: mechanical phrase-matching cannot tell filler from function.

Others are mechanical. Whether `[需要案例]` appears in the deck, whether a heading sits below `note:`, whether the URL that went in came out — these have answers that do not depend on taste.

Pressure existed to blur this line in both directions: encode rewrite rules as lint rules so they'd be enforced, and extend the checker to cover everything the spec calls protected data, which includes names, product names, and table cells.

Both directions are traps. A linted rewrite rule fires on the quotation case and the functional-fragment case, so authors learn to ignore it. A name checker cannot distinguish a rewrite that swapped a product name from one that legitimately rephrased around it, so it either cries wolf or — worse — stays silent and converts "the checker passed" into "nothing was lost."

## Decision

Split by decidability, not by topic.

**Judgment lives in `skill/references/mode-slide-de-ai.md`**, applied by the model at rewrite time. Nothing in Python has an opinion about whether prose sounds natural.

**Only mechanically-decidable properties become Python that exits non-zero**, in `skill/scripts/validate_deck.py`. A property joins that side only if it can be decided without judgment.

Checked: `[需要案例]` in deck content; screen copy below `note:`; presence and count of URLs, dates, numbers, fenced and inline code, and CJK-bracketed quotations, compared deck-wide between source and rewrite.

Deliberately not checked: names, product names, non-numeric table cells, and ASCII `"…"` quotations. ASCII quotes are ambiguous with apostrophes and inch marks; the rest need the judgment this module refuses to make.

## Consequences

- A clean report means nothing was **found**, not that nothing was **lost**. That distinction is stated in the module docstring, the mode reference, and the README, and pinned by `TestCheckerCoverageBoundary` so it cannot quietly become false.
- Adding a check requires showing it is decidable without judgment. This is a deliberately high bar, and the right answer to "why doesn't it check names?" is this ADR, not a new heuristic.
- Protected data is compared deck-wide as a multiset rather than per-slide, because the mode may split, merge, and reorder slides. Per-slide comparison would flag every authorized restructuring.
- The mode's subjective behavior has no automated coverage, by design — the spec scopes offline tests to deterministic syntax and preservation. Exercising it needs a real deck.
- Checks are cheap to state and cheap to trust. The first version of the note check flagged any bullet or numbered line below `note:`, which is ordinary spoken phrasing; it was narrowed to headings, tables, and fences after it fired on a legitimate note. A check that cries wolf is worse than no check, because it trains the reader to skip the output.
