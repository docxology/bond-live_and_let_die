# Manuscript — LIVE AND LET DIE / SAN MONIQUE

Fully generated manuscript. `config.yaml` holds identity + mission metadata;
numbered sections `[0-9]*.md` use `{{TOKEN}}` placeholders hydrated by
`src/live_and_let_die/manuscript_variables.py`.

| File | Role |
| --- | --- |
| `config.yaml` | Paper + mission metadata (single config source) |
| `preamble.md` | Render preamble (sidecar, not token-scanned) |
| `00_abstract.md` … `07_scope_and_related_work.md`, `99_references.md` | Numbered sections (token-scanned, resolved to `output/manuscript/`) |
| `references.bib` | Bibliography records |
| `SYNTAX.md` / `AGENTS.md` / `README.md` / `layer_contract.yaml` | Sidecars (reference only) |

See `SYNTAX.md` for token conventions.

## Sections

| File | Section |
| --- | --- |
| [00_abstract.md](00_abstract.md) | Abstract |
| [01_introduction.md](01_introduction.md) | Introduction |
| [02_methodology.md](02_methodology.md) | Methodology |
| [03_results.md](03_results.md) | Results |
| [04_conclusion.md](04_conclusion.md) | Conclusion |
| [05_experimental_setup.md](05_experimental_setup.md) | Experimental setup |
| [06_reproducibility.md](06_reproducibility.md) | Reproducibility |
| [07_scope_and_related_work.md](07_scope_and_related_work.md) | Scope and related work |
| [99_references.md](99_references.md) | References |

## Render

Prerequisites: Python 3.11+ with `uv`; Pandoc 3.x and XeLaTeX for the PDF.

```bash
uv run python scripts/z_generate_manuscript_variables.py
```

Writes `output/data/manuscript_variables.json` and the token-resolved sections
to `output/manuscript/`. Build the PDF from `output/manuscript/` with Pandoc.

## Standard record

`standard_record/` contains the placeholder-free reading-order summary required by the docxology public-repository standard and listed in `config.yaml` `files`. The authored sections above remain the template-render sources; their template tokens are intentional and hydrated from generated manuscript variables.
