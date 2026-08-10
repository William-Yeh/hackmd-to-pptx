# HackMD to PowerPoint Converter

[![CI](https://github.com/William-Yeh/hackmd-to-pptx/actions/workflows/ci.yml/badge.svg)](https://github.com/William-Yeh/hackmd-to-pptx/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-blue)](https://agentskills.io)

Convert HackMD/Marp-style markdown slides to professional PowerPoint presentations with syntax highlighting and slide master support.

## Features

- **Full Markdown Support** — Bold, italic, code, links, checkboxes
- **GFM Tables** — Markdown tables become real PowerPoint table shapes with a styled header row
- **Syntax Highlighting** — 20+ programming languages with customizable colors
- **Smart Layouts** — Auto-detects section vs content slides
- **Collapsible Sections** — Organize slides with `---` separators
- **Speaker Notes** — Preserve `note:` blocks for presenter view
- **Slide Master** — Edit once, apply to all slides
- **Custom Themes** — Configure colors and fonts via JSON/YAML
- **HackMD `<style>` Blocks** — Top-of-deck CSS is translated to PowerPoint run properties (font size, color, weight) with a WCAG contrast guard
- **簡報去 AI 味** — Rewrite an AI-assisted deck to sound naturally spoken, with a per-slide Before/After comparison and deterministic preservation checks


## Installation

### Recommended: `npx skills`

```bash
npx skills add William-Yeh/hackmd-to-pptx
```

Dependencies are managed automatically by `uv` — no `pip install` needed.

### Manual Install

```bash
git clone https://github.com/William-Yeh/hackmd-to-pptx.git
cd hackmd-to-pptx
uv sync
```

## Usage

After installing, try these prompts with your agent:

- `Convert my slides.md to a PowerPoint presentation`
- `Create a presentation from my Marp slides with syntax highlighting`
- `Merge unit1.md, unit2.md, unit3.md into one deck with a table of contents`
- `Combine these HackMD files into a single PPTX, one section per file`

### CLI Usage

```bash
# Convert a file
uv run skill/scripts/convert.py input.md output.pptx

# Output name defaults to input.pptx
uv run skill/scripts/convert.py presentation.md

# Check a deck's structure (exit 1 on findings)
uv run skill/scripts/validate_deck.py presentation.md
```

### Try the Example

The `examples/` directory contains ready-to-run files:

- `examples/demo.md` — sample markdown with all features demonstrated
- `examples/config.json` — sample JSON configuration
- `examples/config.yaml` — sample YAML configuration

```bash
uv run skill/scripts/convert.py examples/demo.md test-output.pptx
open test-output.pptx        # macOS
# xdg-open test-output.pptx  # Linux
# start test-output.pptx     # Windows
```

## Advanced Usage

### Batch Conversion

```bash
for file in slides/*.md; do
  uv run skill/scripts/convert.py "$file" "output/$(basename "$file" .md).pptx"
done
```

### Merging Multiple Decks

Combine several HackMD/Marp files into one deck. Each input becomes a top-level section, its slides become sub-slides, and a Table of Contents slide is emitted as the first section by default:

```bash
uv run skill/scripts/merge.py deck1.md deck2.md deck3.md -o merged.md
uv run skill/scripts/convert.py merged.md merged.pptx
```

Flags:
- `--title "Combined Deck"` — override the merged file's `title:` and the TOC slide's heading.
- `--no-toc` — suppress the Table of Contents slide.

The first deck's frontmatter and `<style>` block (if any) are carried over to the merged file, and `convert.py` translates the supported CSS subset into PowerPoint run properties. See [skill/SKILL.md](skill/SKILL.md) for the supported selectors/properties and full input requirements.

### 簡報去 AI 味 (De-AI a Deck)

Ask the skill for `簡報去 AI 味` to rewrite an AI-assisted deck so it sounds like a person presenting it. The mode judges each line by what it is doing for the audience rather than by a phrase blacklist — translated filler like 「你帶走」 or "What you take away" gets rewritten, while functional fragments like 「三個限制」 or `Why now?` stay.

It returns a per-slide Before/After comparison (with rationale, note changes, visual recommendations, and warnings) plus one converter-ready deck. Each slide keeps its original language, technical terms are left alone, and facts are never invented — missing examples are marked `[需要案例]` in the comparison only.

This mode runs **only** on an explicit `簡報去 AI 味` request; ordinary conversion and merging never rewrite prose.

Structural and preservation checks are deterministic and scriptable. The validator works on **any** deck, not just rewritten ones — it's useful on hand-written decks too:

```bash
uv run skill/scripts/validate_deck.py rewritten.md
```

It exits non-zero when an editorial marker leaks into the deck, when screen copy is stranded below a `note:` (which the converter would silently narrate instead of display), or — via `validate_rewrite(before, after)` — when a URL, number, date, code span, or 「…」 quotation was lost or invented.

Coverage is deliberately partial: names, product names, and non-numeric table cells are **not** machine-checked, since detecting them needs the same judgment the checker refuses to make. A clean report means nothing was found, not that nothing was lost. See [skill/references/mode-slide-de-ai.md](skill/references/mode-slide-de-ai.md) for the full contract.

### Custom Color Schemes

Create a themed config and copy it as `config.json` before conversion:

```json
{
  "colors": {
    "accent": "00D9FF",
    "codeBlock": "1E1E1E",
    "syntaxKeyword": "C678DD",
    "syntaxString": "98C379",
    "syntaxComment": "5C6370"
  }
}
```

For the full configuration schema (all color and font keys), see [skill/SKILL.md](skill/SKILL.md).

The converter looks for config files in this order: `config.json` → `config.yaml` → `config.yml` → built-in defaults.

### Slide Master

The generated PPTX uses real PowerPoint placeholders, so theme changes propagate automatically:

1. Open the PPTX in PowerPoint
2. Go to **View → Slide Master**
3. Edit "Title Slide" and "Title and Content" layouts
4. Changes apply to all slides

### Output Format

- **Aspect ratio:** 16:9 (10" × 5.625")
- **Section slides:** "Title Slide" layout
- **Content slides:** "Title and Content" layout
- **Sections:** collapsible groups derived from `---` separators

### Adding Language Support

Edit `skill/scripts/convert.py` to add new languages to the `SYNTAX_KEYWORDS` dictionary:

```python
SYNTAX_KEYWORDS = {
    # ... existing languages ...
    'elixir': ['def', 'defp', 'defmodule', 'do', 'end', 'if', 'else'],
    'ex': ['def', 'defp', 'defmodule', 'do', 'end', 'if', 'else'],  # alias
}
```

## Documentation

- **[skill/SKILL.md](skill/SKILL.md)** — Agent skill: routing table, conversion/merge/validation commands, and configuration schema
- **[skill/references/mode-slide-de-ai.md](skill/references/mode-slide-de-ai.md)** — 簡報去 AI 味 rewrite mode contract
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** — Common issues and solutions
- **[SYNTAX.md](SYNTAX.md)** — Full markdown syntax reference
- **[docs/adr/](docs/adr/)** — Architecture decision records
- **[examples/](examples/)** — Sample markdown and config files

## Requirements

- Python 3.9+
- [uv](https://github.com/astral-sh/uv) (manages dependencies automatically)

## Updating

If installed via `npx skills`:

```bash
npx skills update William-Yeh/hackmd-to-pptx
```

If installed manually:

```bash
git pull origin main
uv sync --upgrade
```

## Uninstallation

```bash
rm -rf .venv/
uv cache clean
rm -rf /path/to/hackmd-to-pptx/
```

## Contributing

Contributions welcome. Fork, branch, change, add tests, open a PR.

## License

MIT — see [LICENSE](LICENSE).

## Author

William Yeh <william.pjyeh@gmail.com>

## Acknowledgments

- [python-pptx](https://python-pptx.readthedocs.io/) — PowerPoint generation library
- [HackMD](https://hackmd.io/) — Markdown collaboration platform
- [Marp](https://marp.app/) — Markdown presentation ecosystem
