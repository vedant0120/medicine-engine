import pandas as pd
from scrapers.bootstrap.load_nppa import match_nppa_to_drugs


def _make_nppa_df(entries: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(entries)


def test_exact_match():
    nppa_df = _make_nppa_df([{"drug_name": "Metformin 500mg", "ceiling_price": 10.50}])
    drug_names = ["Metformin 500mg", "Paracetamol 650mg"]
    results = match_nppa_to_drugs(nppa_df, drug_names)
    assert len(results) == 1
    assert results[0]["method"] == "exact"
    assert results[0]["matched_name"] == "Metformin 500mg"
    assert results[0]["ceiling_price"] == 10.50


def test_fuzzy_match_above_threshold():
    nppa_df = _make_nppa_df([{"drug_name": "METFORMIN HYDROCHLORIDE 500MG", "ceiling_price": 10.50}])
    drug_names = ["Metformin Hydrochloride 500mg Tablet", "Paracetamol 650mg"]
    results = match_nppa_to_drugs(nppa_df, drug_names, threshold=70)
    assert len(results) == 1
    assert results[0]["method"] == "fuzzy"
    assert results[0]["matched_name"] is not None
    assert results[0]["score"] >= 70


def test_no_match_returns_unmatched():
    nppa_df = _make_nppa_df([{"drug_name": "XYZNONEXISTENT", "ceiling_price": 5.00}])
    drug_names = ["Metformin 500mg", "Paracetamol 650mg"]
    results = match_nppa_to_drugs(nppa_df, drug_names)
    assert len(results) == 1
    assert results[0]["method"] == "unmatched"
    assert results[0]["matched_name"] is None


def test_skips_empty_name():
    nppa_df = _make_nppa_df([{"drug_name": "", "ceiling_price": 5.00}])
    drug_names = ["Metformin 500mg"]
    results = match_nppa_to_drugs(nppa_df, drug_names)
    assert len(results) == 0
