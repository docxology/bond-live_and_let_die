# Verification — bond-live_and_let_die

```bash
uv sync --locked --python 3.14 --extra dev
uv run --no-sync --python 3.14 pytest tests/ --cov=src --cov-fail-under=90
uv run --no-sync --python 3.14 ruff check src/ scripts/ tests/
uv run --no-sync --python 3.14 mypy src/ scripts/
uv run --no-sync --python 3.14 python scripts/vendor.py --check
```

The test suite covers the six pure domain modules, the frozen `bond_api` MissionProvider adapter, layer contract, token hydration, figure rendering/link resolution, vendor provenance, and manuscript variables. CI runs the same gates. The docxology standard checker verifies docs/manuscript/API/versioning/CI metadata.
