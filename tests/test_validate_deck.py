"""Deterministic structural checks for rewritten decks.

Naturalness is judged by the model at runtime; nothing here has an opinion
about prose. These tests cover only mechanically decidable properties.
"""

import pytest

from validate_deck import validate_deck, validate_rewrite


def codes(report):
    return {f.code for f in report.findings}


class TestEditorialMarkers:
    def test_editorial_marker_in_deck_is_rejected(self):
        deck = "# Intro\n\n----\n\n## Results\n\n- Adoption rose [需要案例]"
        report = validate_deck(deck)
        assert not report.ok
        assert "EDITORIAL_MARKER_IN_DECK" in codes(report)

    def test_marker_finding_names_the_slide(self):
        deck = "# Intro\n\n----\n\n## Results\n\n- Adoption rose [需要案例]"
        finding = next(
            f for f in validate_deck(deck).findings
            if f.code == "EDITORIAL_MARKER_IN_DECK"
        )
        assert finding.slide == 2

    def test_marker_inside_a_note_is_still_rejected(self):
        deck = "## Results\n\n- Adoption rose\n\nnote:\nmention the pilot [需要案例]"
        assert "EDITORIAL_MARKER_IN_DECK" in codes(validate_deck(deck))

    def test_clean_deck_has_no_marker_finding(self):
        deck = "# Intro\n\n----\n\n## Results\n\n- Adoption rose"
        assert validate_deck(deck).ok


class TestTerminalNotes:
    """`parse_slide` folds everything after `note:` into the note, so screen
    copy placed below one is silently narrated instead of displayed."""

    def test_heading_after_note_is_rejected(self):
        deck = "## Results\n\n- Adoption rose\n\nnote:\nspoken words\n\n## Stranded slide"
        report = validate_deck(deck)
        assert not report.ok
        assert "NOTE_NOT_TERMINAL" in codes(report)

    def test_table_after_note_is_rejected(self):
        deck = "## Results\n\nnote:\nspoken words\n\n| Region | Users |\n|---|---|\n| APAC | 12 |"
        assert "NOTE_NOT_TERMINAL" in codes(validate_deck(deck))

    def test_enumerated_narration_is_accepted(self):
        """Listing points aloud is ordinary in a note and must not be flagged."""
        deck = "## Results\n\n- Adoption rose\n\nnote:\n講三點\n1. 先講背景\n2. 再講數字"
        assert validate_deck(deck).ok

    def test_bulleted_narration_is_accepted(self):
        deck = "## Results\n\n- Adoption rose\n\nnote:\nremember to mention\n- the pilot\n- the timeline"
        assert validate_deck(deck).ok

    def test_terminal_note_is_accepted(self):
        deck = "## Results\n\n- Adoption rose\n\nnote:\nspoken words"
        assert validate_deck(deck).ok

    def test_multi_line_note_body_is_accepted(self):
        deck = "## Results\n\n- Adoption rose\n\nnote:\nfirst line\nsecond line"
        assert validate_deck(deck).ok

    def test_note_keyword_inside_a_fence_is_not_a_note(self):
        deck = "## Config\n\n```yaml\nnote: not a speaker note\nkey: value\n```"
        assert validate_deck(deck).ok

    def test_finding_names_the_offending_slide(self):
        deck = "# Intro\n\n----\n\n## Results\n\nnote:\nspoken\n\n## Stranded"
        finding = next(
            f for f in validate_deck(deck).findings if f.code == "NOTE_NOT_TERMINAL"
        )
        assert finding.slide == 2


class TestProtectedData:
    """Hard data must survive a rewrite verbatim. Comparison is deck-wide so
    that authorized splitting, merging, and reordering don't read as loss."""

    def test_dropped_url_is_reported(self):
        before = "## Source\n\n- See https://example.com/report for detail"
        after = "## Source\n\n- See the report for detail"
        report = validate_rewrite(before, after)
        assert not report.ok
        assert "PROTECTED_DATA_LOST" in codes(report)

    def test_altered_number_is_reported(self):
        before = "## Growth\n\n- Revenue rose 42% last year"
        after = "## Growth\n\n- Revenue rose 47% last year"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_altered_date_is_reported(self):
        before = "## Timeline\n\n- Shipped 2024-03-01"
        after = "## Timeline\n\n- Shipped 2024-03-08"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_modified_code_block_is_reported(self):
        before = "## API\n\n```python\nclient.fetch(timeout=30)\n```"
        after = "## API\n\n```python\nclient.fetch(timeout=60)\n```"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_rewritten_prose_around_intact_data_is_accepted(self):
        before = "## Growth\n\n- What you take away: revenue rose 42% by 2024-03-01"
        after = "## Growth\n\n- 營收在 2024-03-01 前成長 42%"
        assert validate_rewrite(before, after).ok

    def test_reordered_slides_do_not_report_loss(self):
        before = "## A\n\n- ships 2024-01-01\n\n----\n\n## B\n\n- costs 99 USD"
        after = "## B\n\n- costs 99 USD\n\n----\n\n## A\n\n- ships 2024-01-01"
        assert validate_rewrite(before, after).ok

    def test_split_slide_does_not_report_loss(self):
        before = "## Both\n\n- ships 2024-01-01\n- costs 99 USD"
        after = "## Ship\n\n- ships 2024-01-01\n\n----\n\n## Cost\n\n- costs 99 USD"
        assert validate_rewrite(before, after).ok

    def test_merged_slides_do_not_report_loss(self):
        before = "## Ship\n\n- ships 2024-01-01\n\n----\n\n## Cost\n\n- costs 99 USD"
        after = "## Plan\n\n- ships 2024-01-01\n- costs 99 USD"
        assert validate_rewrite(before, after).ok

    def test_added_number_is_flagged_as_fabrication(self):
        before = "## Growth\n\n- Revenue rose sharply"
        after = "## Growth\n\n- Revenue rose 42%"
        assert "PROTECTED_DATA_INVENTED" in codes(validate_rewrite(before, after))

    def test_rewrite_report_still_checks_deck_rules(self):
        before = "## Growth\n\n- Revenue rose"
        after = "## Growth\n\n- Revenue rose [需要案例]"
        assert "EDITORIAL_MARKER_IN_DECK" in codes(validate_rewrite(before, after))


class TestConfigurationIsNotContent:
    """Frontmatter and the deck-level <style> block are configuration; mining
    them for figures would report a theme tweak as lost data."""

    @pytest.mark.parametrize(
        "deck, old, new",
        [
            (
                "---\ntitle: D\n---\n\n<style>\nh1 { font-size: 44px; }\n</style>\n\n"
                "# Title\n\n- stable text",
                "44px",
                "40px",
            ),
            (
                "---\ntitle: D\n---\n\n<style>\nh1 { color: #0891B2; }\n</style>\n\n"
                "# Title\n\n- stable text",
                "#0891B2",
                "#DC2626",
            ),
            (
                "---\ntitle: D\nparginate: 1\n---\n\n# Title\n\n- stable text",
                "parginate: 1",
                "parginate: 2",
            ),
        ],
        ids=["style-font-size", "style-colour", "frontmatter"],
    )
    def test_configuration_edit_is_not_data_loss(self, deck, old, new):
        assert validate_rewrite(deck, deck.replace(old, new)).ok

    def test_body_figures_are_still_checked(self):
        before = "---\ntitle: D\n---\n\n<style>\nh1 { font-size: 44px; }\n</style>\n\n# T\n\n- rose 42%"
        after = before.replace("42%", "47%")
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))


class TestFabricationGuards:
    def test_invented_quotation_is_reported(self):
        before = "## T\n\n- plain line"
        after = "## T\n\n- 「新造的引言」"
        assert "QUOTATION_INVENTED" in codes(validate_rewrite(before, after))

    def test_altered_inline_code_is_reported(self):
        before = "## T\n\n- run `git rebase -i` first"
        after = "## T\n\n- run `git merge` first"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_inline_code_version_is_not_double_counted(self):
        deck = "## T\n\n- pin `python-pptx>=0.6.21` in the lockfile"
        assert validate_rewrite(deck, deck).ok

    def test_prose_around_intact_inline_code_may_change(self):
        before = "## T\n\n- What you take away: run `git rebase -i`"
        after = "## T\n\n- 先跑 `git rebase -i`"
        assert validate_rewrite(before, after).ok


class TestMalformedInput:
    """Findings must not go silently missing when the deck is malformed —
    an unterminated fence is exactly what a bad rewrite could introduce."""

    def test_unterminated_fence_still_protects_its_code(self):
        before = "## API\n\n```python\nclient.fetch(timeout=30)"
        after = "## API\n\n```python\nclient.fetch(timeout=99)"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_unterminated_fence_identical_rewrite_is_clean(self):
        deck = "## API\n\n```python\nclient.fetch(timeout=30)"
        assert validate_rewrite(deck, deck).ok

    def test_figure_at_end_of_sentence_survives_rephrasing(self):
        """A trailing period is punctuation, not part of the figure. Capturing
        it reports a loss and an invention on an ordinary prose edit."""
        before = "## Growth\n\n- Revenue reached 99."
        after = "## Growth\n\n- Revenue reached 99 by year end"
        assert validate_rewrite(before, after).ok

    def test_altered_figure_at_end_of_sentence_is_still_caught(self):
        before = "## Growth\n\n- Revenue reached 99."
        after = "## Growth\n\n- Revenue reached 42."
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))

    def test_decimal_figures_are_still_matched_whole(self):
        before = "## Pi\n\n- ratio 3.14 holds"
        after = "## Pi\n\n- ratio 3.15 holds"
        assert "PROTECTED_DATA_LOST" in codes(validate_rewrite(before, after))


class TestSlideNumbering:
    """Finding slide numbers must match the converter's slide order. The
    parser drops slides with neither title nor content, so any independently
    derived numbering drifts the moment a deck contains one."""

    def test_number_matches_converter_after_a_skipped_slide(self):
        deck = "# One\n\n----\n\n### subtitle only\n\n----\n\n## Three [需要案例]"
        finding = next(
            f for f in validate_deck(deck).findings
            if f.code == "EDITORIAL_MARKER_IN_DECK"
        )
        assert finding.slide == 2

    def test_numbering_survives_a_blank_slide(self):
        deck = "# One\n\n----\n\n\n\n----\n\n## Three [需要案例]"
        finding = next(
            f for f in validate_deck(deck).findings
            if f.code == "EDITORIAL_MARKER_IN_DECK"
        )
        assert finding.slide == 2
