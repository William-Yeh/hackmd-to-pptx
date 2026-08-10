# 簡報去 AI 味（Slide De-AI Mode）

Rewrite an AI-assisted HackMD deck so it sounds like a person presenting it. Runs only on an explicit `簡報去 AI 味` request — ordinary conversion and merging never trigger it.

The deck is an executable document, not an essay. Every rewrite must survive the converter, and every fact must survive unchanged.

## What AI 味 means on a slide

Slide copy fails differently from prose. Long-form tells (段落幾何均一, 路標詞開頭) barely apply — slides are fragments by nature. Judge **communicative function** instead: what is this line doing for the audience, and would a speaker say it that way?

The dominant tell is **translation-shaped pseudo-speech**: English presentation idiom rendered morpheme-by-morpheme into Chinese, or generic deck-filler in either language.

|語言|AI 味|問題|改寫方向|
|---|---|---|---|
|中文|你帶走|"what you take away" 的逐詞直譯，中文不這樣說|直接講結論：「所以結論是…」或就寫那個結論|
|中文|接著看它接起來|"watch it come together" 的直譯，無實義|講真正發生的事：「三個元件在這裡收斂」|
|English|What you take away|Deck filler; tells the audience they should be learning instead of teaching them|State the takeaway itself|
|English|Watch it come together|Narrates the slide instead of saying anything|Name what connects, or cut|

Other tells: every slide titled with the same grammatical shape; bullets padded to a uniform three; 空洞誇讚 applied evenly (每個論點都「關鍵」「重要」); hedging that guards no real risk; a closing slide that restates without landing.

**陸詞滲漏** is worth a flag in Taiwan decks — 視頻→影片、軟件→軟體、高質量→高品質、互聯網→網際網路. Respect the ambiguity whitelist (優化、通過、平台、水平) and leave them alone.

## Shortness is not the test

A fragment is fine when it does a job. Do not expand anything merely because it is short.

- 「三個限制」as a section heading — keep. It labels what follows.
- `Why now?` as a slide title — keep. It poses the question the slide answers.
- 「你帶走」— rewrite. It is not doing a job; it is translated filler.

The test is function, never length, and never a phrase blacklist alone. A phrase on the table above can still be correct in context — if 「你帶走」 appears inside a quotation, it is protected data and stays verbatim.

## Language and terminology

Each slide keeps the language it was written in. Never translate a slide, never normalize a bilingual deck toward one language, and never "fix" a deliberately bilingual title.

Established technical terms stay exactly as written, in whichever language they appear — `event sourcing`, `CQRS`, `p99`, 「相依注入」. Do not localize a term the deck has already established, and do not swap between a term and its translation for variety.

## Screen copy first, notes second

Fix what the audience reads before what the speaker says. A slide that only works because the narration rescues it is still a broken slide.

1. Make the visible copy carry its own meaning.
2. Then make the note support it — adding context, timing, or the transition into the next slide.

A note must never carry content the audience needs to see, and never merely restate the bullets aloud.

**Note mechanics.** Speaker notes are a lowercase `note:` block, last thing in the slide, nothing after it. Content placed below a `note:` is silently narrated instead of displayed — the converter will not warn you, so the validator checks it.

Rewrite existing notes for spoken delivery. Add a note **only** when the visible content is genuinely insufficient to present from. A section divider or a self-explanatory slide gets no note just for uniformity.

## Structural edits

Splitting, merging, and reordering are authorized when they make the argument clearer. Record lineage for every one:

- split — `S04 → S04a + S04b`
- merge — `S07 + S08 → S07`
- reorder — keep the source ID, note the new position

Source IDs stay stable so a reviewer can trace any resulting slide back. Never renumber the source deck to make the lineage look tidy.

## Never invent

Do not add a fact, example, citation, figure, date, name, or causal explanation that is not in the source deck.

Where an example would genuinely help, mark `[需要案例]` **in the comparison only**. It must never appear in the converter-ready deck — that is a hard validator failure, not a style preference.

**Protected hard data**, preserved exactly unless the source itself supplies a replacement: code, URLs, numbers, dates, names, product names, quotations, table data. Rewrite the prose around a figure freely; never touch the figure.

When two slides contradict each other, record it as a warning on the relevant slide and leave **both** facts as written. Do not pick a side, average them, or quietly drop one — the presenter owns that call.

## Outputs

Produce two artifacts, in this order.

### 1. Per-slide comparison

Every resulting slide gets a record, including unchanged ones. Eight fields:

|欄位|內容|
|---|---|
|Slide ID|Stable source ID (`S04`, `S04a`)|
|Structural action|unchanged / rewritten / split / merged / reordered, with lineage|
|Before|Original screen copy|
|After|Rewritten screen copy|
|Rationale|Which tell was fixed and why this wording|
|Speaker note|added / rewritten / unchanged, recorded separately from screen copy|
|Visual recommendation|Production advice — comparison only, never deck content|
|Warnings|Missing evidence, contradictions, `[需要案例]`|

### 2. Converter-ready deck

One complete deck, not a diff. It must contain no `[需要案例]`, no editorial commentary, and no visual-production notes — those live in the comparison. Preserve frontmatter, the top-level `<style>` block, supported Markdown, links, tables, checkboxes, code fences, separators, and terminal note placement.

## Validate before returning

Deck structure and preservation are checked mechanically. Do not eyeball them:

```bash
uv run scripts/validate_deck.py rewritten.md
```

To additionally verify nothing was lost or invented against the source:

```python
from validate_deck import validate_rewrite
report = validate_rewrite(original_text, rewritten_text)
```

`PROTECTED_DATA_LOST` / `PROTECTED_DATA_INVENTED` / `QUOTATION_ALTERED` / `QUOTATION_INVENTED` mean a fact moved — fix the deck, never the checker.

**The checker's coverage is partial, and a clean report is not a clearance.** It verifies URLs, dates, numbers, fenced and inline code, and 「…」 quotations. It does **not** check names, product names, non-numeric table cells, or ASCII `"…"` quotations — those need judgment it deliberately refuses to make. Re-read those yourself before returning; a silent checker is not agreement.

Then confirm the deck still converts:

```bash
uv run scripts/convert.py rewritten.md /tmp/check.pptx
```

## Deck size

Up to 30 slides: rewrite in one pass, return both artifacts together.

Over 30: process by `---` major section, then return **one merged deck** plus the complete comparison. Stable IDs and lineage must survive the merge — a reviewer should not be able to tell where the section boundaries fell.
