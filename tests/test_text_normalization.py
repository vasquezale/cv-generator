"""Tests for safe technical skill normalization."""

from cv_generator.text_normalization import (
    contains_skill_term,
    normalize_skill_key,
    remove_skill_terms,
    skill_keys_equal,
)


def test_normalize_skill_key_keeps_c_family_distinct():
    assert normalize_skill_key("C") != normalize_skill_key("C++")
    assert normalize_skill_key("C") != normalize_skill_key("C#")
    assert normalize_skill_key("C++") != normalize_skill_key("C#")


def test_normalize_skill_key_handles_common_format_variants():
    assert skill_keys_equal("Power BI", "power-bi")
    assert skill_keys_equal("Power BI", "powerbi")
    assert skill_keys_equal("Node.js", "node js")
    assert skill_keys_equal("Node.js", "nodejs")


def test_normalize_skill_key_does_not_invent_semantic_aliases():
    assert not skill_keys_equal("scikit-learn", "sklearn")
    assert not skill_keys_equal("SystemVerilog", "Verilog")
    assert not skill_keys_equal(".NET", "NET")


def test_contains_skill_term_avoids_partial_matches():
    assert contains_skill_term("Built firmware in C for a lab assignment.", "C")
    assert not contains_skill_term("technical context", "C")
    assert not contains_skill_term("Used C++ for simulation.", "C")
    assert contains_skill_term("Created a Power-BI report.", "Power BI")
    assert contains_skill_term("Built a Node js service.", "Node.js")


def test_remove_skill_terms_avoids_partial_removals():
    assert remove_skill_terms("technical context with C++", ["C"]) == "technical context with C++"
    assert remove_skill_terms("Used pandas, Python, and SQL.", ["pandas", "SQL"]) == (
        "Used Python, and."
    )
