"""The preservation fixture must survive parsing and validation intact.

Covers the structures a rewrite is most likely to damage: frontmatter, a
deck-level <style> block, fenced code containing a separator, tables, links,
checkboxes, and terminal notes.
"""

import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from pptx import Presentation

from convert import parse_markdown
from validate_deck import validate_deck, validate_rewrite

SCRIPTS = Path(__file__).resolve().parent.parent / "skill" / "scripts"
CONVERT_SCRIPT = str(SCRIPTS / "convert.py")
VALIDATE_SCRIPT = str(SCRIPTS / "validate_deck.py")
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "preservation_deck.md"


@pytest.fixture
def deck_text():
    return FIXTURE.read_text(encoding="utf-8")


@pytest.fixture
def slides(deck_text):
    return parse_markdown(deck_text)


def by_title(slides, title):
    """Select a slide by its heading so tests survive fixture reordering."""
    return next(s for s in slides if s["title"] and title in s["title"])


class TestFixtureStructure:
    def test_separator_in_fence_does_not_split(self, slides):
        assert len(slides) == 5

    def test_frontmatter_is_not_slide_content(self, slides):
        assert all("type: slide" not in str(s) for s in slides)

    def test_style_block_is_lifted_not_rendered(self, slides):
        assert slides.style_overrides
        assert all(".reveal" not in str(s) for s in slides)

    def test_yaml_fence_survives_with_its_separator(self, slides):
        slide = by_title(slides, "Config sample")
        block = next(c for c in slide["content"] if c["type"] == "codeblock")
        assert "---" in block["content"]
        assert block["content"].splitlines() == [
            "service: api", "---", "replicas: 3", "timeout: 30",
        ]

    def test_table_rows_are_parsed(self, slides):
        slide = by_title(slides, "Regional numbers")
        table = next(c for c in slide["content"] if c["type"] == "table")
        assert table["header"] == ["Region", "Users", "Revenue"]
        assert table["rows"][0] == ["APAC", "1,200", "99 USD"]

    def test_checkboxes_are_parsed(self, slides):
        slide = by_title(slides, "Checklist")
        texts = [c["text"] for c in slide["content"] if c["type"] == "bullet"]
        assert any(t.startswith("☑") for t in texts)
        assert any(t.startswith("☐") for t in texts)

    def test_notes_are_terminal_and_captured(self, slides):
        assert by_title(slides, "Why now?")["notes"] == "開場先講清楚為什麼是現在"
        assert by_title(slides, "Checklist")["notes"].startswith("這裡把數字帶過去就好")


class TestFixtureValidates:
    def test_fixture_is_a_valid_deck(self, deck_text):
        report = validate_deck(deck_text)
        assert report.ok, [f"{f.code}: {f.message}" for f in report.findings]

    def test_identity_rewrite_reports_nothing(self, deck_text):
        assert validate_rewrite(deck_text, deck_text).ok

    def test_quoted_ai_phrase_is_protected_data(self, deck_text):
        """「你帶走」inside a quotation stays verbatim; the mode rewrites the
        tell, but never edits a quotation that contains it."""
        rewritten = deck_text.replace("「你帶走的是三個限制」", "「所以結論是三個限制」")
        assert "QUOTATION_ALTERED" in {
            f.code for f in validate_rewrite(deck_text, rewritten).findings
        }


class TestFixtureConverts:
    """The rewrite contract is only meaningful if the deck still converts."""

    def test_fixture_produces_a_pptx(self, tmp_output_dir):
        out = tmp_output_dir / "preservation.pptx"
        result = subprocess.run(
            [sys.executable, CONVERT_SCRIPT, str(FIXTURE), str(out)],
            capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
        assert zipfile.is_zipfile(out)

    def test_fenced_separator_does_not_add_a_slide(self, tmp_output_dir):
        out = tmp_output_dir / "preservation.pptx"
        subprocess.run(
            [sys.executable, CONVERT_SCRIPT, str(FIXTURE), str(out)],
            capture_output=True, text=True,
        )
        assert len(Presentation(str(out)).slides) == 5


class TestValidatorCLI:
    def test_clean_deck_exits_zero(self):
        result = subprocess.run(
            [sys.executable, VALIDATE_SCRIPT, str(FIXTURE)],
            capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr

    def test_marker_in_deck_exits_one(self, tmp_path):
        bad = tmp_path / "bad.md"
        bad.write_text("## Results\n\n- Adoption rose [需要案例]", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, VALIDATE_SCRIPT, str(bad)],
            capture_output=True, text=True,
        )
        assert result.returncode == 1
        assert "EDITORIAL_MARKER_IN_DECK" in result.stderr


class TestCheckerCoverageBoundary:
    """The checker's silence is not a clearance. These pin the documented
    blind spots so the boundary is asserted, not just described in prose."""

    def test_inline_code_in_fixture_is_protected(self, deck_text):
        rewritten = deck_text.replace("`git rebase -i`", "`git merge`")
        assert "PROTECTED_DATA_LOST" in {
            f.code for f in validate_rewrite(deck_text, rewritten).findings
        }

    def test_product_names_are_not_machine_checked(self, deck_text):
        """Documented limitation: a swapped product name passes silently, so
        the mode reference tells the model to re-read names itself."""
        rewritten = deck_text.replace("Widget Pro", "Gadget Max")
        assert validate_rewrite(deck_text, rewritten).ok


class TestValidatorCLIErrors:
    """Exit 1 means "the deck has findings" per SKILL.md and TROUBLESHOOTING.md.
    An unreadable file must not borrow that code."""

    def test_missing_file_exits_2_with_a_message(self, tmp_path):
        result = subprocess.run(
            [sys.executable, VALIDATE_SCRIPT, str(tmp_path / "nope.md")],
            capture_output=True, text=True,
        )
        assert result.returncode == 2
        assert "Traceback" not in result.stderr
        assert "nope.md" in result.stderr

    def test_directory_argument_exits_2(self, tmp_path):
        result = subprocess.run(
            [sys.executable, VALIDATE_SCRIPT, str(tmp_path)],
            capture_output=True, text=True,
        )
        assert result.returncode == 2
        assert "Traceback" not in result.stderr

    def test_no_argument_exits_2(self):
        result = subprocess.run(
            [sys.executable, VALIDATE_SCRIPT],
            capture_output=True, text=True,
        )
        assert result.returncode == 2
