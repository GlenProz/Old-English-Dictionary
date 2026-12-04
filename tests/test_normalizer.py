from scripts.normalizer import (
    expand_optional_parens,
    extract_clark_hall_ned_pointers,
    norm_t1_exact_length,
    norm_t2_dental,
    norm_t3_unmacroned,
    norm_t4_ws_fold,
)


def test_acute_to_macron_preserves_vowel_length() -> None:
    assert norm_t1_exact_length("á-brémende") == "ābrēmende"
    assert norm_t1_exact_length("Ós-wíne") == "ōswīne"
    assert norm_t1_exact_length("fǽr-wundor") == "fǣrwundor"
    # Short 'ar' vs long 'ār' must remain distinct at Tiers 1 and 2
    assert norm_t2_dental("ár") == "ār"
    assert norm_t2_dental("ar") == "ar"
    assert norm_t2_dental("ár") != norm_t2_dental("ar")


def test_dental_palatal_and_ws_folding() -> None:
    assert norm_t2_dental("fǣðm") == norm_t2_dental("fǣþm")
    assert norm_t2_dental("ċild") == "cild"
    assert norm_t3_unmacroned("ābrūcan") == "abrucan"
    # BT -ness vs CH -nes
    assert norm_t4_ws_fold("á-blinnedness") == norm_t4_ws_fold("āblinnednes")
    # -stl- vs -sl-
    assert norm_t4_ws_fold("á-brastlian") == norm_t4_ws_fold("ābraslian")


def test_expand_optional_parens() -> None:
    assert expand_optional_parens("ābit(e)rian") == ["ābitrian", "ābiterian"]
    assert expand_optional_parens("abbud") == ["abbud"]


def test_extract_clark_hall_ned_pointers() -> None:
    # Inline living sense with comma before closing quote + italic source ref
    p_live = '<p><a id="word_abbud"><b class="entry">abbud</b></a> m. ‘<i>abbot</i>,’ <i>BH, Chr</i>; Æ.</p>'
    inl, brk, lat = extract_clark_hall_ned_pointers(p_live)
    assert inl == ["abbot"]
    assert brk == []
    assert lat is False

    # Bracketed obsolete NED heading
    p_obs = '<p><a id="word_aqbeqodan"><b class="entry">ābēodan<sup>2</sup></b></a> <i>to order</i>, <i>AO</i>. [‘<i>abede</i>’]</p>'
    inl2, brk2, lat2 = extract_clark_hall_ned_pointers(p_obs)
    assert inl2 == []
    assert brk2 == ["abede"]
    assert lat2 is False

    # Latin-only gloss (zero other italics) must be excluded from English NED pointers
    p_lat = '<p><a id="word_aqcaeqglod"><b class="entry">ācǣglod</b></a> ‘<i>serratus</i>,’ <span class="smallcaps">Nar</span> 20.</p>'
    inl3, brk3, lat3 = extract_clark_hall_ned_pointers(p_lat)
    assert inl3 == []
    assert brk3 == []
    assert lat3 is True

    # Transcriber hover title="..." quotes must not leak into NED pointers
    p_title = '<p><b class="entry"><ins class="mycorr" title="text reads ‘āblȳsian’">āblysian</ins></b> <i>to blush</i>.</p>'
    inl4, brk4, lat4 = extract_clark_hall_ned_pointers(p_title)
    assert inl4 == []
    assert brk4 == []
