# Code Map — Old-English-Dictionary

_Last updated: 2026-12-04T21:14Z_

## 1. System Spine (Data & Control Flow)

1. **Raw Ingest (`scripts/fetch_raw.py`):** Downloads and SHA-256-verifies public-domain / `CC BY 4.0` source corpora (LINDAT Bosworth-Toller CSV + Project Gutenberg #31543 Clark Hall HTML/TXT) into `ANG_RAW_DIR` (`D:\Old-English-Dictionary_Media\raw\` on dev workstation; never committed to Git).
2. **Deterministic Normalization (`scripts/normalizer.py`):** Pure orthographic folding tiers (unifying BT acute vowel-length marks with CH macrons, `ð/þ`, `+`/`±` `ge-` markers, West Saxon suffix/vowel alternations) and Clark Hall inline vs. bracketed NED pointer extraction.
3. **Empirical Spine Diagnostics (`scripts/measure_spine.py`):** Parses all `62,815` BT entries and `27,605` substantive CH lemmas, computing 4-tier deterministic alignment (`85.36%`) and auditing the 1916 OED1 `U`/`W`/`Y` fascicle cliff.
4. **Planned Build Artifacts:** Separate `ang_spine.sqlite` (`CC BY 4.0`) and `ang_outcomes.sqlite` (`CC BY-SA 4.0`) compiled reproducibly from raw inputs + Git-tracked append-only ID/override ledgers; see `docs/ARCHITECTURE-SPIKE.md`.

## 2. Directory & Entrypoint Map

| Path | Owns | Key Entrypoints |
|---|---|---|
| `pyproject.toml` | `uv` Python >=3.12 package metadata and `pytest` config | `uv sync`, `uv run pytest` |
| `scripts/fetch_raw.py` | Idempotent corpus downloader & SHA-256 verifier | `uv run python -m scripts.fetch_raw` |
| `scripts/normalizer.py` | Pure OE orthographic tiers & Clark Hall NED quote parser | Imported by `scripts/measure_spine.py` |
| `scripts/measure_spine.py` | Full BT + Clark Hall parse, alignment & NED cliff CLI | `uv run python -m scripts.measure_spine` |
| `tests/test_normalizer.py` | Offline unit tests for diacritics, folding & NED quote rules | `uv run pytest` |
| `docs/ARCHITECTURE-SPIKE.md` | License split, provenance design & Phase 1 measured metrics | Reference doc |

## 3. Verification Gates

- **Fast offline unit tests:** `uv run pytest`
- **Verify local raw corpora checksums:** `uv run python -m scripts.fetch_raw --verify-only`
- **Reproduce full empirical spine & NED report (~6s):** `uv run python -m scripts.measure_spine`

## 4. Landmines & Invariants

- **Never name artifacts `oed_*`:** Use ISO 639-3 `ang_*` (`ang_spine.sqlite`, `ang_outcomes.sqlite`) to avoid confusion with the proprietary *Oxford English Dictionary*.
- **License boundary (`CC BY 4.0` vs. `CC BY-SA 4.0`):** LINDAT Bosworth-Toller is `CC BY 4.0` (never label derived files `CC0`). Keep Wiktionary/Kaikki (`CC BY-SA 4.0`) strictly out of `ang_spine`.
- **1916 OED1 `U`/`W`/`Y` cliff:** Clark Hall (Jan 1916) predates OED1 fascicles for `U` (`1.7%` pointers), `W` (`6.3%`, COD fallback without obsolete ME words), and parts of `Y` (`7.4%`). Never treat missing NED pointers on `U/W/Y` as uniform evidence of post-1066 loss.
- **Windows UTF-8 stdout:** Every CLI script must call `sys.stdout.reconfigure(encoding="utf-8")` before printing `þ`, `ð`, `æ`, or macrons.
- **No large files or secrets in Git:** Raw dumps and compiled SQLite DBs live in `D:\Old-English-Dictionary_Media\`; credentials belong only in `C:\Users\gpro9\.claude\secrets\Personal\Old-English-Dictionary\`.
