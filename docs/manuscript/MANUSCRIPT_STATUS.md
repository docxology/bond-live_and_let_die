# Manuscript Status

- **Project:** bond-live_and_let_die
- **Manuscript title:** Live and Let Die: SAN MONIQUE — Special-Agent Mission Software
- **Location:** `docs/manuscript/` (canonical source). `output/manuscript/` holds token-resolved copies produced by `scripts/z_generate_manuscript_variables.py`; it is generated, never edited by hand.
- **Type:** Maintained film-package manuscript (9 section files: `00_abstract.md` … `07_scope_and_related_work.md`, `99_references.md`), plus `config.yaml`, `preamble.md`, `references.bib`, `layer_contract.yaml` and the `AGENTS.md` / `SYNTAX.md` sidecars.
- **Status file purpose:** Tracks publication-readiness of the content in this directory. The numbered sections are the maintained source; every metric in them is a `{{TOKEN}}` hydrated from `config.yaml` and `src/live_and_let_die/manuscript_variables.py`, so no result is hand-authored.
- **Current revision:** `HEAD f81f25f77f4ff04526e8a8f6e03a66c07edcb65b` (`git rev-parse HEAD` when this file was written).
- **Publication decision / evidence boundary:** `config.yaml` carries the paper and mission identity with `doi: null` and no venue record. No DOI or venue is claimed here beyond what the config records.
