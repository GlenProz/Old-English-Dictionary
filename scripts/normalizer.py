"""
@module scripts/normalizer.py
@owns Pure deterministic Old English orthographic normalization and Clark Hall NED quote extraction.
@invariants Tier 1 & 2 preserve vowel-length distinctions (unifying BT acutes with CH macrons); zero LLM calls.
@sideEffects Pure / read-only.
@verify uv run pytest tests/test_normalizer.py
"""

from __future__ import annotations

import html as html_lib
import re
import unicodedata

# WHY: Bosworth-Toller encodes long vowels with acute accents (á, é, í, ó, ú, ý, ǽ),
# whereas Clark Hall encodes long vowels with macrons (ā, ē, ī, ō, ū, ȳ, ǣ).
ACUTE_TO_MACRON = str.maketrans({
    "á": "ā", "é": "ē", "í": "ī", "ó": "ō", "ú": "ū", "ý": "ȳ", "ǽ": "ǣ",
    "Á": "Ā", "É": "Ē", "Í": "Ī", "Ó": "Ō", "Ú": "Ū", "Ý": "Ȳ", "Ǽ": "Ǣ",
})

MACRON_STRIP = str.maketrans({
    "ā": "a", "ē": "e", "ī": "i", "ō": "o", "ū": "u", "ȳ": "y", "ǣ": "æ",
    "Ā": "A", "Ē": "E", "Ī": "I", "Ō": "O", "Ū": "U", "Ȳ": "Y", "Ǣ": "Æ",
    "ċ": "c", "ġ": "g", "Ċ": "C", "Ġ": "G",
})


def expand_optional_parens(form: str) -> list[str]:
    """Expand short optional parenthetical letters, e.g. 'ābit(e)rian' -> ['ābitrian', 'ābiterian']."""
    m = re.search(r"\(([a-zāēīōūȳǣæðþáéíóúýǽ]{1,3})\)", form)
    if m and not form.startswith("("):
        without_p = form[:m.start()] + form[m.end():]
        with_p = form[:m.start()] + m.group(1) + form[m.end():]
        return [without_p, with_p]
    return [re.sub(r"\([^)]*\)", "", form)]


def norm_t1_exact_length(s: str) -> str:
    """Tier 1: Unify BT acutes with CH macrons, lowercase, strip hyphens/editorial punctuation."""
    s = unicodedata.normalize("NFC", s).translate(ACUTE_TO_MACRON).lower()
    s = s.replace("-", "").replace(" ", "").replace("·", "").replace("*", "").replace("?", "")
    return s.strip()


def norm_t2_dental(s: str) -> str:
    """Tier 2: Unify ð/þ -> þ and strip palatal dots while preserving vowel length."""
    return norm_t1_exact_length(s).replace("ð", "þ").replace("ċ", "c").replace("ġ", "g")


def norm_t3_unmacroned(s: str) -> str:
    """Tier 3: Relax vowel-length diacritics while preserving þ and æ."""
    return norm_t2_dental(s).translate(MACRON_STRIP)


def norm_t4_ws_fold(s: str) -> str:
    """Tier 4: Standard West Saxon / suffix equivalence folding (BT -ness vs CH -nes, ie/i/y, geminates)."""
    s = norm_t3_unmacroned(s)
    s = re.sub(r"(ness|niss|nyss|nes|nis|nys|nesse|nisse|nysse)$", "nes", s)
    s = re.sub(r"(ung|ing)$", "ung", s)
    s = re.sub(r"ian$", "an", s)
    s = s.replace("ie", "i").replace("y", "i").replace("io", "eo").replace("æ", "e")
    s = s.replace("ud", "od").replace("isse", "esse").replace("stl", "sl")
    s = re.sub(r"([bcdfglmnprst])\1", r"\1", s)
    return s


def extract_clark_hall_ned_pointers(p_html: str) -> tuple[list[str], list[str], bool]:
    """
    Extract (inline_living_pointers, bracketed_obsolete_pointers, excluded_latin_only)
    from a Clark Hall <p> HTML block per 1916 Preface #4 & Note 1.
    """
    # WHY: Transcriber hover popups use single quotes inside title="..." attributes.
    p_notitle = re.sub(r'\s+title="[^"]*"', "", p_html)

    bracket_raw = re.findall(r"\[[^\]]*?‘<i>([^<]+)</i>[,;:.?!]?[’'][^\]]*?\]", p_notitle)
    bracket_ned = [html_lib.unescape(x).strip(" ,.;:!?") for x in bracket_raw if x.strip(" ,.;:!?")]

    p_no_brk = re.sub(r"\[[^\]]*\]", "", p_notitle)
    # WHY: Parenthetical ('<i>proficere</i>') marks Latin glossary lemmas, not English NED headings.
    p_no_paren_q = re.sub(r"\(\s*‘<i>[^<]+</i>[,;:.?!]?[’']\s*\)", "", p_no_brk)

    raw_inline = re.findall(
        r"‘<i>([^<]+)</i>[,;:.?!]?[’']|<i>‘([^<’']+)’[,;:.?!]?</i>",
        p_no_paren_q,
    )
    inline_candidates = [
        html_lib.unescape(a or b).strip(" ,.;:!?")
        for a, b in raw_inline
        if (a or b).strip(" ,.;:!?")
    ]

    # WHY: Entries like `ācǣglod ‘serratus,’ Nar 20` have a single Latin lemma in quotes and zero
    # other italic English definitions or italic NED source tags.
    stripped_quotes = re.sub(
        r"‘<i>[^<]+</i>[,;:.?!]?[’']|<i>‘[^<’']+’[,;:.?!]?</i>",
        "",
        p_no_paren_q,
    )
    other_italics = re.findall(r"<i>([^<]+)</i>", stripped_quotes)
    if inline_candidates and not other_italics:
        return [], bracket_ned, True

    return inline_candidates, bracket_ned, False
