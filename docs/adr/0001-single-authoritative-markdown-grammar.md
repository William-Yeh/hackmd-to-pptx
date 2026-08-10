# ADR-0001: One authoritative HackMD grammar, shared by converter and validator

Date: 2026-08-10

## Status

Accepted

## Context

The `簡報去 AI 味` rewrite mode needs deterministic structural validation: an editorial marker must not reach the deck, a `note:` must stay terminal, hard data must survive a rewrite. Every one of those checks needs to know where slides begin and end.

While building it, `parse_markdown` turned out to be wrong about exactly that. It split sections and sub-slides with `re.split(r'\n---\n', content)` and had no fence awareness, so a separator line inside a fenced block was treated as a slide boundary. That did two things at once: it invented a slide, and it tore the fence in half — leaving an opener with no closer, which `parse_slide` then swallowed as unterminated code. A two-slide deck containing a YAML sample became three slides with the code block silently gone. The converter reported nothing.

This is a converter bug, not a rewrite-mode bug. It corrupted ordinary conversion for anyone whose deck showed multi-document YAML, HackMD markup, or a shell heredoc.

Two options:

**Approach A — give the validator its own splitter.** The new feature carries a fence-aware splitter; `convert.py` is left alone. Isolates new work from a pre-existing bug and touches nothing anyone already depends on. But the repository then has two disagreeing definitions of "a slide", and the converter keeps losing content.

**Approach B — fix the shared function and import it.** `convert.split_outside_fences` becomes fence-aware; `validate_deck` imports it. One grammar, and the fix reaches ordinary conversion.

`merge.py` had already solved the same problem for its own scanning with `_iter_lines_outside_fences`, so the repository was one step from a third reading of the grammar.

## Decision

Approach B. `convert.split_outside_fences` performs both separator splits, and `parse_markdown` records each surviving slide's raw text under a `source` key so consumers needing the original text read it off the parser.

`convert.parse_markdown` is the authoritative HackMD grammar. Anything needing slide boundaries calls it; nothing re-derives them. `validate_deck._slide_sources` is one line — a list comprehension over `parse_markdown` — precisely so there is nothing left to disagree with.

## Consequences

- Grammar changes land in one place. The validator cannot disagree with the converter about what a slide is, which is the property that makes its findings trustworthy.
- The fix changed output for existing decks containing separator-like text in fences. Those decks previously lost content silently and now convert correctly — a fix, but observable, and the reason it shipped as its own commit (`feb320f`).
- `validate_deck.py` takes a hard import dependency on `convert.py` and mirrors its PEP 723 dependency block so it still runs standalone under `uv run`. `tests/test_pep723.py` guards that block.
- Partial reuse of a grammar is a second grammar wearing the first one's name, and it failed twice here before the `source` key settled it. An early draft hand-rolled frontmatter stripping and skipped `extract_style_block`, so it mined the deck's CSS for figures and reported a theme tweak as lost data. The replacement composed the converter's own helpers and still drifted: `parse_markdown` drops slides with neither title nor content, so a subtitle-only slide shifted every later slide number in a finding by one. Only reading the parser's output directly removed the class of bug.
- **Fence *detection* remains duplicated** across `convert.split_outside_fences`, `merge._is_fence_line`, and `validate_deck._is_fence_line`. Consolidating means editing `merge.py`, which this feature does not otherwise touch. Deferred deliberately: the unit worth sharing is the splitting *function*, not a one-line `startswith` predicate. Revisit if a fourth copy appears, or if `~~~` support is ever added — that would require all three to change in lockstep.
- `~~~` fences remain unrecognized, so a `---` inside one still splits the deck and drops the block. Documented rather than fixed (SYNTAX.md, "Separators Inside Code Fences"), because tilde fences are unused here and protecting them means editing every detection site plus `parse_slide` for a hypothetical user.
