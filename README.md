# Old-English-Dictionary

An open-source Old English (`ang`) lexical crosswalk and accessible multi-dictionary explorer, linking foundational scholarly dictionaries under persistent IDs with strict license and provenance separation.

## Quickstart (Reproducing Phase 1 Spine Analysis)

Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).

```powershell
# 1. Install dev dependencies (pytest)
uv sync

# 2. Run offline normalization & parser unit tests
uv run pytest

# 3. Fetch & SHA-256-verify public-domain / CC-BY source corpora
#    (Defaults to D:\Old-English-Dictionary_Media\raw; override via --raw-dir or ANG_RAW_DIR)
uv run python -m scripts.fetch_raw

# 4. Reproduce full Bosworth-Toller + Clark Hall alignment & NED pointer metrics (~6s)
uv run python -m scripts.measure_spine
```

## Documentation

- **Architecture & Phase 1 Empirical Findings:** [docs/ARCHITECTURE-SPIKE.md](docs/ARCHITECTURE-SPIKE.md)
- **Codebase & Verification Map:** [docs/CODE-MAP.md](docs/CODE-MAP.md)

## Licensing Note

- Repository source code: MIT.
- Upstream corpora fetched by `scripts/fetch_raw.py`:
  - **Bosworth-Toller Anglo-Saxon Dictionary Online** (Charles University, Prague — LINDAT `hdl.handle.net/11234/1-3532`): **CC BY 4.0**.
  - **J.R. Clark Hall, *A Concise Anglo-Saxon Dictionary* (2nd ed., 1916)** (Project Gutenberg EBook #31543): **Public Domain**.
