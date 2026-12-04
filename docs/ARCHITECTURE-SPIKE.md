# Architecture & Empirical Feasibility Summary (Phase 1 Spike)

_Last updated: 2026-12-04T21:14Z_

## 1. Purpose & Epistemic Stance

`Old-English-Dictionary` builds an accessible, hyperlinked multi-dictionary web explorer and open-source dataset for Old English (`ang`), backed by reproducible record linkage across foundational scholarly lexicons.

To maintain strict scholarly credibility:
- **Record linkage, not invented philology:** The pipeline performs deterministic entity resolution across cited dictionaries and reports **explicit source attestations** rather than making causal claims (such as *"displaced by Old French"*) or treating missing downstream entries as proven extinction.
- **License hygiene by physical separation:**
  1. **`ang_spine.sqlite` (`CC BY 4.0`):** Built exclusively from Charles University's LINDAT Bosworth-Toller dump (`CC BY 4.0`, `hdl.handle.net/11234/1-3532`) and J.R. Clark Hall's *Concise Anglo-Saxon Dictionary* (2nd ed. 1916, `Public Domain`, Project Gutenberg #31543). Zero ShareAlike data enters this build.
  2. **`ang_outcomes.sqlite` (`CC BY-SA 4.0`):** Optional extension joining `ang_spine` with Wiktionary/Kaikki (`CC BY-SA 4.0`) and `CC BY 4.0` dialectal resources (e.g., Innsbruck *EDD Online*).
- **Zero-API-key reproducibility:** Persistent `ang_NNNNNN` IDs, accepted ambiguity adjudications, and hash-locked maintainer overrides will live in append-only Git-tracked JSONL ledgers (`data/ledgers/`) so any external clone can rebuild SQLite artifacts deterministically offline without paid API keys.

---

## 2. Empirical Phase 1 Measurements (`scripts/measure_spine.py`)

Measured deterministically in ~6 seconds with zero LLM calls:

1. **Bosworth-Toller (`bosworth_entries_export.csv`):**
   - `62,815` XML-tagged rows (`0` malformed CSV rows) → `59,835` lexical entries (excl. 28 letter headers, 1,793 affixes, 1,169 `delete="1"` rows) → `53,605` substantive entries across `40,388` normalized forms.
   - `11,370` (`18.1%`) are Toller 1921 Supplement `add="1"` rows; `15,239` (`24.3%`) have `<checked>1</checked>`.
2. **Clark Hall 1916 (`pg31543_clark_hall.html`):**
   - `27,605` substantive lemma entries + `8,701` `X = Y` variant redirects (`7,730` hyperlinked aliases across `5,156` target lemmas) + `244` principal-part cross-references + `151` affixes.
3. **Deterministic Alignment (`Clark Hall` → `Bosworth-Toller`):**
   - **Tier 1 (Exact spelling + vowel length, unifying BT acutes ↔ CH macrons):** `15,287` (`55.38%`)
   - **Tier 2 (`+`/`±` `ge-`, `ð/þ`, CH `X = Y` aliases):** `17,545` (`63.56%`)
   - **Tier 3 (Vowel-length relaxed):** `21,423` (`77.61%`)
   - **Tier 4 (Standard West Saxon `-ness/-nes`, `-ung/-ing`, `-ian/-an`, `ie/i/y`, geminates):** **`23,565` (`85.36%`)**
   - `19,446` (`70.44%` of all CH) resolve to an unambiguous 1-to-1 base BT entry; `4,119` (`14.92%`) form multi-entry homograph/split clusters.
4. **Clark Hall's NED Pointers & the 1916 `U` / `W` / `Y` Fascicle Cliff:**
   - Clark Hall's typography separates **inline living Modern English reflexes** (`‘<i>abide</i>’`: `2,229` lemmas, `8.07%`) from **bracketed obsolete/Middle English OED1 headings** (`[‘<i>abede</i>’]`: `2,524` lemmas, `9.14%`), totaling `4,698` (`17.02%`).
   - Across `A–T` (plus `Æ`, `Þ`), pointer coverage sits between `12.9%` and `26.6%`. However, because OED1 (1884–1928) had not finished publishing **`U`, `W`, and `Y`** by January 1916, pointer rates drop sharply in **`U` (`1.7%` across 1,573 lemmas)**, **`W` (`6.3%` across 2,348 lemmas — COD fallback omitted obsolete ME words)**, and **`Y` (`7.4%` across 256 lemmas)**. Downstream outcome statistics must explicitly account for this `4,177`-lemma (`15.1%`) publication artifact.

---

## 3. Next Gate Before Full Spine Build

1. **200-Lemma Benchmark (Spike Test B):** Stratify 200 Old English lemmas across `A–T` and `U/W/Y`, verify ground-truth attestation history against published scholarship / MED, and measure open-source recall across Wiktionary/Kaikki + Wright's *EDD*.
2. **Specialist Outreach:** Contact Ondřej Tichý (Charles University, Prague) and Javier Martín Arista (University of La Rioja) to coordinate on open persistent-ID crosswalk standards and spot-check methodology.
