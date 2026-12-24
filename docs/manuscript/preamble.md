# Preamble

This manuscript is fully generated from the codebase. Every metric is a
`{{TOKEN}}` hydrated by `src/live_and_let_die/manuscript_variables.py` from the
pure domain core and `docs/manuscript/config.yaml` — no number is hand-authored in
prose. Sections are copied to `output/manuscript/` by
`scripts/z_generate_manuscript_variables.py`, which fails in strict mode on any
unresolved token.
