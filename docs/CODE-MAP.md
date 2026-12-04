# Code Map — Old-English-Dictionary

_Last updated: 2026-12-04T03:30Z_

## Spine & Layout

- `README.md` — Repo overview and pointers to Drive brain and media storage.
- `docs/CODE-MAP.md` — This file; repo layout, entrypoints, and verification commands.
- `.gitignore` — Excludes `.env*`, secrets, build caches, and large datasets/DBs.

## Entrypoints

_(None yet — stack selection and initial prototype pending Phase 1 research.)_

## Verification Commands

_(None yet — will be added once the initial app/pipeline is scaffolded.)_

## Landmines & Invariants

- **Do not commit large datasets or master DBs** to git; store master corpora, SQLite/Parquet dumps, and media in `D:\Old-English-Dictionary_Media\`.
- **Do not store secrets** in the repo or Drive; credentials belong in `C:\Users\gpro9\.claude\secrets\Personal\Old-English-Dictionary\`.
- **Notes stay on Drive** (`G:\My Drive\Claude\projects\Old-English-Dictionary\`), not in the git repo.
