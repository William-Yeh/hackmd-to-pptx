#!/usr/bin/env -S uv run --script
# Inline metadata for standalone execution (uv run skill/scripts/validate_deck.py).
# Mirrors convert.py's dependencies because this module imports it for the
# authoritative HackMD grammar.
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "python-pptx>=0.6.21",
#   "lxml>=4.9.0",
#   "PyYAML>=6.0",
# ]
# ///
"""Deterministic structural validation for rewritten HackMD decks.

The `簡報去 AI 味` mode rewrites prose, which is a judgment call the model makes
at runtime. This module makes no such judgments: it answers only the questions
that have mechanical answers — does the converter still accept the deck, are
speaker notes still terminal, did an editorial marker leak into audience-facing
content, was protected hard data carried through unchanged.

Coverage is deliberately partial. URLs, dates, numbers, fenced and inline code,
and CJK-bracketed quotations are checked; **names, product names, and
non-numeric table cells are not**, because detecting them reliably needs the
same judgment this module refuses to make. A clean report means nothing was
found, not that nothing was lost — those categories must be reviewed by reading.

Deck structure comes from `convert.parse_markdown` so the repository keeps one
authoritative HackMD grammar.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from convert import parse_markdown  # noqa: E402

#: Editorial markers that belong in the comparison, never in the deck.
EDITORIAL_MARKERS = ("[需要案例]",)


def _is_fence_line(line: str) -> bool:
    """Triple-backtick fence open/close, matching `parse_slide`.

    `convert.split_outside_fences` and `merge._is_fence_line` each carry their
    own copy of this test; unifying all three would mean editing two modules
    this feature does not otherwise touch.
    """
    return line.strip().startswith("```")


@dataclass(frozen=True)
class Finding:
    """One structural problem, addressed to a specific slide where possible."""

    code: str
    message: str
    slide: int | None = None


@dataclass
class ValidationReport:
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.findings

    def add(self, code: str, message: str, slide: int | None = None) -> None:
        self.findings.append(Finding(code=code, message=message, slide=slide))


def _slide_sources(deck_text: str) -> list[str]:
    """Return raw source text per slide, in the converter's own slide order.

    Read straight off `parse_markdown`, so the validator and the converter
    cannot disagree about which slides exist. Deriving boundaries separately
    looked equivalent but was not: the parser drops slides with neither title
    nor content, so a subtitle-only slide shifted every later slide number in a
    finding by one.

    Frontmatter and the deck-level `<style>` block never appear here — the
    parser strips them as configuration, which also keeps CSS out of the
    protected-data scan, where a theme tweak would read as lost data.
    """
    return [slide["source"] for slide in parse_markdown(deck_text)]


def _check_editorial_markers(sources: list[str], report: ValidationReport) -> None:
    for idx, source in enumerate(sources, start=1):
        for marker in EDITORIAL_MARKERS:
            if marker in source:
                report.add(
                    "EDITORIAL_MARKER_IN_DECK",
                    f"{marker} belongs in the comparison, not the deck",
                    slide=idx,
                )


def _check_terminal_notes(sources: list[str], report: ValidationReport) -> None:
    """Flag screen copy sitting below a `note:` marker.

    `parse_slide` folds every line after `note:` into the note body, so a
    stranded bullet is narrated rather than displayed — a silent content loss
    the converter never reports.
    """
    for idx, source in enumerate(sources, start=1):
        in_fence = False
        seen_note = False
        for line in source.split("\n"):
            stripped = line.strip()
            if _is_fence_line(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if stripped.lower().startswith("note:"):
                seen_note = True
                continue
            if seen_note and _is_screen_copy(stripped):
                report.add(
                    "NOTE_NOT_TERMINAL",
                    "screen copy appears after `note:` and would be narrated, not displayed",
                    slide=idx,
                )
                break


def _is_screen_copy(stripped_line: str) -> bool:
    """Whether a line below `note:` is displayed content rather than narration.

    Only markup that cannot plausibly be spoken counts: headings, tables, and
    fences. Bullets and numbered lines are deliberately excluded — enumerating
    points is ordinary in a spoken note, and flagging them would train the
    reader to ignore this finding.
    """
    return bool(re.match(r"^(#{1,6}\s|\||```)", stripped_line))


def validate_deck(deck_text: str) -> ValidationReport:
    """Check a converter-ready deck for structural and preservation problems."""
    report = ValidationReport()
    sources = _slide_sources(deck_text)
    _check_editorial_markers(sources, report)
    _check_terminal_notes(sources, report)
    return report


#: Inline `code` spans, protected for the same reason fenced blocks are.
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

#: Hard data the rewrite may reposition but never alter. Ordered longest-match
#: first so a date is captured whole rather than as three separate numbers.
#:
#: The decimal part requires a following digit, so sentence-final punctuation
#: ("reached 99.") is not captured as part of the figure — that would report a
#: loss and an invention every time a rewrite moved a number off the end of a
#: sentence, which is ordinary correct output for this mode.
_PROTECTED_PATTERNS = (
    ("URL", re.compile(r"https?://[^\s)\]<>\"']+")),
    ("date", re.compile(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}")),
    ("number", re.compile(r"\d[\d,]*(?:\.\d+)?%?")),
)


#: Quotation styles treated as verbatim source material. CJK brackets and
#: typographic quotes only — the straight ASCII quote is too common in ordinary
#: prose and code to attribute to a quotation.
_QUOTATION_RE = re.compile(r"「[^」]*」|『[^』]*』|“[^”]*”")


def _extract_values(sources: list[str]) -> tuple[Counter[tuple[str, str]], Counter[str]]:
    """Count (protected values, quotations) across a deck's slide sources.

    Both counts come from one walk because they need the same split: code is
    protected wholesale, and everything else is prose to be mined. Code is
    never mined for figures — reformatting a snippet would otherwise read as a
    dozen separate losses, and any edit to code is a finding on its own.
    """
    values: Counter[tuple[str, str]] = Counter()
    quotations: Counter[str] = Counter()
    for source in sources:
        blocks, prose_lines = _partition_fences(source)
        for block in blocks:
            values[("code", block)] += 1
        prose = "\n".join(prose_lines)
        for span in _INLINE_CODE_RE.findall(prose):
            values[("inline code", span)] += 1
        for match in _QUOTATION_RE.findall(prose):
            quotations[match] += 1
        # Inline code is counted whole, then removed so a version number inside
        # it is not also counted as a bare figure.
        remaining = _INLINE_CODE_RE.sub(" ", prose)
        for kind, pattern in _PROTECTED_PATTERNS:
            for match in pattern.findall(remaining):
                values[(kind, match)] += 1
            # Consume matches so a date isn't re-counted as bare numbers.
            remaining = pattern.sub(" ", remaining)
    return values, quotations


def _partition_fences(source: str) -> tuple[list[str], list[str]]:
    """Split a slide into (fenced code blocks, everything else).

    Both halves are needed together on every call site — code is protected
    wholesale while prose is mined for figures — so one walk produces both and
    the fence state is tracked in exactly one place.

    An unterminated fence keeps its content as a block. `parse_slide` treats
    the remainder of the slide as code, so dropping it here would quietly
    exempt it from protection — a false negative in the direction that matters.
    """
    blocks: list[str] = []
    prose: list[str] = []
    current: list[str] | None = None
    for line in source.split("\n"):
        if _is_fence_line(line):
            if current is None:
                current = []
            else:
                blocks.append("\n".join(current))
                current = None
            continue
        if current is None:
            prose.append(line)
        else:
            current.append(line)
    if current is not None:
        blocks.append("\n".join(current))
    return blocks, prose


def validate_rewrite(before: str, after: str) -> ValidationReport:
    """Check a rewritten deck against its source.

    Applies every single-deck rule to `after`, then compares protected hard data
    deck-wide. Comparison is deck-wide because the mode may split, merge, and
    reorder slides; only disappearance or invention is a finding.

    Quotations are compared as whole units rather than mined for figures: a
    quotation is source material even when it contains a phrase the mode would
    otherwise rewrite. Both directions are checked, because an invented
    quotation puts words in a real person's mouth.
    """
    report = validate_deck(after)
    original, original_quotations = _extract_values(_slide_sources(before))
    rewritten, rewritten_quotations = _extract_values(_slide_sources(after))

    for (kind, value), count in (original - rewritten).items():
        report.add(
            "PROTECTED_DATA_LOST",
            f"{kind} {value!r} appears {count} fewer time(s) after rewriting",
        )
    for (kind, value), count in (rewritten - original).items():
        report.add(
            "PROTECTED_DATA_INVENTED",
            f"{kind} {value!r} appears {count} more time(s) and is not in the source",
        )
    for quotation, count in (original_quotations - rewritten_quotations).items():
        report.add(
            "QUOTATION_ALTERED",
            f"quotation {quotation!r} was altered or dropped ({count} occurrence(s))",
        )
    for quotation, count in (rewritten_quotations - original_quotations).items():
        report.add(
            "QUOTATION_INVENTED",
            f"quotation {quotation!r} is not in the source ({count} occurrence(s))",
        )
    return report


def main(argv: list[str]) -> int:
    """Exit 0 when clean, 1 when the deck has findings, 2 when it can't be read.

    An unreadable file must not exit 1: callers documented in SKILL.md treat
    that as "the deck has problems", which a typo'd path is not.
    """
    if len(argv) != 1:
        print("usage: validate_deck.py DECK.md", file=sys.stderr)
        return 2
    try:
        deck_text = Path(argv[0]).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"cannot read {argv[0]}: {exc.strerror}", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(f"cannot read {argv[0]}: not valid UTF-8 text", file=sys.stderr)
        return 2
    report = validate_deck(deck_text)
    for finding in report.findings:
        where = f"slide {finding.slide}" if finding.slide else "deck"
        print(f"{finding.code}: {where}: {finding.message}", file=sys.stderr)
    if report.ok:
        print("OK")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
