"""
@module scripts/measure_spine.py
@owns Empirical parser anatomy, 4-tier BT/Clark Hall deterministic alignment, and NED cliff diagnostics.
@invariants Read-only over raw corpora; deterministic across runs; zero LLM or network calls.
@sideEffects Reads raw files from ANG_RAW_DIR; optionally writes JSON metrics report to --json-out.
@verify uv run python -m scripts.measure_spine
"""

from __future__ import annotations

import argparse
import csv
import html as html_lib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.normalizer import (
    expand_optional_parens,
    extract_clark_hall_ned_pointers,
    norm_t1_exact_length,
    norm_t2_dental,
    norm_t3_unmacroned,
    norm_t4_ws_fold,
)

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(50_000_000)

DEFAULT_RAW_DIR = Path(os.environ.get("ANG_RAW_DIR", r"D:\Old-English-Dictionary_Media\raw"))

INFLECTED_XREF_RE = re.compile(
    r"^(?:\([^)]*\)\s*)?(?:<i>)?(?:pret\.|pp\.|pres\.|imp\.|pl\.|sg\.|gs\.|ds\.|as\.|gp\.|dp\.|np\.|comp\.|sup\.|superl\.|compar\.)[^.]*\b(?:of|v\.)\b",
    re.IGNORECASE,
)


def parse_bosworth_toller(bt_csv: Path) -> tuple[list[dict[str, Any]], Counter[str]]:
    entries: list[dict[str, Any]] = []
    flags: Counter[str] = Counter()

    with bt_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter=";", quotechar='"')
        next(reader)
        for row in reader:
            if len(row) < 3:
                flags["malformed_csv_row"] += 1
                continue
            eid, hw, body = int(row[0]), row[1].strip(), row[2]
            m_entry = re.search(r"<entry\s+([^>]+)>", body)
            attrs = dict(re.findall(r'([a-zA-Z0-9_-]+)="([^"]*)"', m_entry.group(1))) if m_entry else {}
            m_orth = re.search(r"<orth>(.*?)</orth>", body, re.DOTALL)
            orth = html_lib.unescape(re.sub(r"<[^>]+>", "", m_orth.group(1)).strip()) if m_orth else hw
            m_pos = re.search(r"<pos>(.*?)</pos>", body, re.DOTALL)
            pos = m_pos.group(1).strip() if m_pos else ""
            m_checked = re.search(r"<checked>(\d+)</checked>", body)
            checked = int(m_checked.group(1)) if m_checked else 0

            has_def = bool(re.search(r"<def>\s*\S", body))
            has_ex = bool(re.search(r"<ex>", body))
            has_see = bool(re.search(r"<see>", body))

            is_lh = attrs.get("lh") == "1"
            is_affix = attrs.get("prefix") == "1" or attrs.get("suffix") == "1" or orth.startswith("-") or orth.endswith("-")
            is_add = attrs.get("add") == "1"
            is_del = attrs.get("delete") == "1"
            is_sub = attrs.get("substitute") == "1"
            is_xref_only = not has_def and not has_ex and has_see and not is_add

            if is_lh:
                flags["letter_header"] += 1
            if is_affix:
                flags["affix"] += 1
            if is_add:
                flags["supp_add"] += 1
            if is_del:
                flags["supp_delete"] += 1
            if is_sub:
                flags["supp_substitute"] += 1
            if is_xref_only:
                flags["xref_only"] += 1
            if checked:
                flags["checked_1"] += 1
            if pos:
                flags["has_pos"] += 1

            entries.append({
                "id": eid,
                "orth": orth,
                "pos": pos,
                "is_lh": is_lh,
                "is_affix": is_affix,
                "is_add": is_add,
                "is_del": is_del,
                "is_xref_only": is_xref_only,
            })

    return entries, flags


def parse_clark_hall(ch_html_path: Path) -> tuple[list[dict[str, Any]], dict[str, list[str]], Counter[str]]:
    ch_html = ch_html_path.read_text(encoding="utf-8")
    start_idx = ch_html.rfind("<p", 0, ch_html.find('<a id="word_a">'))
    end_idx = ch_html.rfind("<h", start_idx, ch_html.find("THE FULL PROJECT GUTENBERG", start_idx))
    main_html = ch_html[start_idx:end_idx]

    p_blocks = re.findall(r"<p[^>]*>.*?</p>", main_html, re.DOTALL)
    entries: list[dict[str, Any]] = []
    variant_aliases: dict[str, list[str]] = defaultdict(list)
    counts: Counter[str] = Counter()

    for idx_p, p in enumerate(p_blocks):
        if 'class="entry"' not in p:
            continue
        p_notitle = re.sub(r'\s+title="[^"]*"', "", p)
        m_anchor = re.search(r'<a\s+id="(word_[^"]+)"', p_notitle)
        anchor = m_anchor.group(1) if m_anchor else f"unanch_{idx_p}"

        b_matches = re.findall(r'<b class="entry">(.*?)</b>', p_notitle, re.DOTALL)
        raw_hw_html = b_matches[0] if b_matches else ""
        hw_clean = html_lib.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<sup>.*?</sup>", "", raw_hw_html))).strip()

        pre_window = html_lib.unescape(re.sub(r"<[^>]+>", "", p_notitle[: p_notitle.find(raw_hw_html) + len(raw_hw_html)]))
        has_plus = "+" in pre_window and "±" not in pre_window
        has_plusminus = "±" in pre_window

        plain_p = html_lib.unescape(re.sub(r"<[^>]+>", "", p_notitle)).strip()
        after_hw = plain_p[plain_p.find(hw_clean) + len(hw_clean) :].strip() if hw_clean in plain_p else plain_p

        is_affix = hw_clean.startswith("-") or hw_clean.endswith("-")
        p_after_b = p_notitle[p_notitle.find("</b>") + 4 :]
        is_eq_xref = bool(re.match(r"^\s*(?:</a>)?\s*(?:\([^)]*\)\s*)*(?:==|=|v\.\s*<a)", p_after_b)) and not bool(
            re.search(r"<i>(?!v\.|cf\.|add|for|read)[^<]{3,}</i>", p_after_b.split("=")[0])
        )
        if is_eq_xref:
            after_link = re.sub(r"^.*?</a>", "", p_after_b, count=1)
            if re.search(r"<i>[^<]{2,}</i>", after_link):
                is_eq_xref = False

        is_infl_xref = bool(INFLECTED_XREF_RE.match(after_hw))

        if is_eq_xref:
            counts["variant_xref_entry"] += 1
            for tgt in re.findall(r'href="#(word_[^"]+)"', p_after_b):
                variant_aliases[tgt].append(hw_clean)
            continue
        if is_affix:
            counts["affix_entry"] += 1
            continue
        if is_infl_xref:
            counts["inflected_form_xref"] += 1
            continue

        counts["substantive_lemma"] += 1
        inline_ned, bracket_ned, excluded_latin = extract_clark_hall_ned_pointers(p)
        if excluded_latin:
            counts["latin_only_gloss_quote_excluded"] += 1

        entries.append({
            "anchor": anchor,
            "hw": hw_clean,
            "has_plus": has_plus,
            "has_plusminus": has_plusminus,
            "inline_ned": inline_ned,
            "bracket_ned": bracket_ned,
        })

    return entries, variant_aliases, counts


def build_bt_index(entries: list[dict[str, Any]], fn: Any, expand_ge: bool = False) -> dict[str, list[dict[str, Any]]]:
    idx: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in entries:
        for rp in (p.strip() for p in re.split(r"[,;]", e["orth"]) if p.strip()):
            for exp in expand_optional_parens(rp):
                k = fn(exp)
                if not k:
                    continue
                idx[k].append(e)
                if expand_ge and k.startswith("ge") and len(k) > 3:
                    idx[k[2:]].append(e)
    return idx


def get_ch_forms(e: dict[str, Any], variant_aliases: dict[str, list[str]]) -> list[str]:
    forms: list[str] = []
    raw_parts = [p.strip().lstrip("+±") for p in e["hw"].split(",") if p.strip()]
    stem = raw_parts[0].rsplit("-", 1)[0] if raw_parts and "-" in raw_parts[0] and not raw_parts[0].endswith("-") else ""
    for rp in raw_parts:
        if rp.startswith("-") and stem:
            rp = stem + rp[1:]
        for exp in expand_optional_parens(rp):
            if e["has_plus"]:
                forms.extend(["ge" + exp, exp])
            elif e["has_plusminus"]:
                forms.extend([exp, "ge" + exp])
            else:
                forms.append(exp)
    for alias in variant_aliases.get(e["anchor"], []):
        for exp in expand_optional_parens(alias.strip().lstrip("+±")):
            forms.append(exp)
    return forms


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic BT + Clark Hall spine & NED diagnostics.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR, help="Directory containing raw downloads")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON path for summary metrics")
    args = parser.parse_args()

    bt_csv = args.raw_dir / "bosworth_entries_export.csv"
    ch_html = args.raw_dir / "pg31543_clark_hall.html"
    if not bt_csv.exists() or not ch_html.exists():
        print(f"Missing raw files in {args.raw_dir}. Run `uv run python -m scripts.fetch_raw` first.", file=sys.stderr)
        return 1

    bt_entries, bt_flags = parse_bosworth_toller(bt_csv)
    bt_lexical = [e for e in bt_entries if not e["is_lh"] and not e["is_affix"] and not e["is_del"]]
    ch_entries, variant_aliases, ch_counts = parse_clark_hall(ch_html)

    bt_idx_t1 = build_bt_index(bt_lexical, norm_t1_exact_length, expand_ge=False)
    bt_idx_t2 = build_bt_index(bt_lexical, norm_t2_dental, expand_ge=True)
    bt_idx_t3 = build_bt_index(bt_lexical, norm_t3_unmacroned, expand_ge=True)
    bt_idx_t4 = build_bt_index(bt_lexical, norm_t4_ws_fold, expand_ge=True)

    tier_hits: Counter[str] = Counter()
    ambig_hits: Counter[str] = Counter()

    for e in ch_entries:
        forms = get_ch_forms(e, variant_aliases)
        matched_bt = None
        matched_tier = None
        for t_name, fn, idx in [
            ("tier1_exact_length", norm_t1_exact_length, bt_idx_t1),
            ("tier2_ge_dental_aliases", norm_t2_dental, bt_idx_t2),
            ("tier3_unmacroned", norm_t3_unmacroned, bt_idx_t3),
            ("tier4_ws_dialect_fold", norm_t4_ws_fold, bt_idx_t4),
        ]:
            hits = []
            for f_str in forms:
                k = fn(f_str)
                if k and k in idx:
                    hits.extend(idx[k])
            if hits:
                matched_bt = list({b["id"]: b for b in hits}.values())
                matched_tier = t_name
                break

        if matched_tier and matched_bt is not None:
            tier_hits[matched_tier] += 1
            tier_hits["TOTAL_MATCHED"] += 1
            base_bt = [b for b in matched_bt if not b["is_add"] and not b["is_xref_only"]]
            if len(matched_bt) == 1 or len(base_bt) == 1:
                ambig_hits["1_to_1_unambiguous_base"] += 1
            else:
                ambig_hits["1_to_many_homograph_or_split"] += 1
        else:
            tier_hits["UNMATCHED"] += 1

    tot = len(ch_entries)
    inl_cnt = sum(1 for e in ch_entries if e["inline_ned"])
    brk_cnt = sum(1 for e in ch_entries if e["bracket_ned"])
    any_cnt = sum(1 for e in ch_entries if e["inline_ned"] or e["bracket_ned"])

    print(f"Bosworth-Toller rows: {len(bt_entries):,} (lexical: {len(bt_lexical):,})")
    print(f"Clark Hall substantive lemmas: {tot:,} (+ {ch_counts['variant_xref_entry']:,} variant redirects)")
    print(f"Deterministic alignment (Tier 1-4): {tier_hits['TOTAL_MATCHED']:,} / {tot:,} ({tier_hits['TOTAL_MATCHED']/tot*100:.2f}%)")
    print(f"  1-to-1 unambiguous base: {ambig_hits['1_to_1_unambiguous_base']:,} ({ambig_hits['1_to_1_unambiguous_base']/tot*100:.2f}%)")
    print(f"  Multi-entry cluster:     {ambig_hits['1_to_many_homograph_or_split']:,} ({ambig_hits['1_to_many_homograph_or_split']/tot*100:.2f}%)")
    print(f"NED/COD pointers: {any_cnt:,} ({any_cnt/tot*100:.2f}%) [inline living: {inl_cnt:,}, bracketed obs: {brk_cnt:,}]")

    if args.json_out:
        summary = {
            "bt_total_rows": len(bt_entries),
            "bt_lexical_rows": len(bt_lexical),
            "bt_flags": dict(bt_flags),
            "ch_counts": dict(ch_counts),
            "alignment_tiers": dict(tier_hits),
            "ambiguity": dict(ambig_hits),
            "ned_pointers": {"inline_living": inl_cnt, "bracket_obsolete": brk_cnt, "any": any_cnt},
        }
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
