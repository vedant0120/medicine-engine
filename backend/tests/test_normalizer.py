from unittest.mock import AsyncMock, patch
import pytest
from app.services.normalizer_service import clean_drug_name, NormalizerService


# --- Step 1: clean_drug_name ---

def test_clean_removes_tablet_suffix():
    assert clean_drug_name("Paracetamol 500mg Tablet") == "PARACETAMOL 500MG"


def test_clean_removes_capsule_suffix():
    assert clean_drug_name("Amoxicillin 250mg Capsule") == "AMOXICILLIN 250MG"


def test_clean_standardizes_strength():
    assert clean_drug_name("Amoxicillin 250 mg Cap") == "AMOXICILLIN 250MG"


def test_clean_removes_special_chars():
    result = clean_drug_name("Crocin® Advance 500mg")
    assert "CROCIN" in result
    assert "500MG" in result


def test_clean_collapses_whitespace():
    assert "  " not in clean_drug_name("Drug   Name   500mg   Tab")


# --- Step 2: Exact match ---

@pytest.mark.anyio
async def test_exact_match_returns_confidence_1():
    svc = NormalizerService({"PARACETAMOL 500MG": "drug-abc"})
    result = await svc.normalize("Paracetamol 500mg Tablet")
    assert result.drug_id == "drug-abc"
    assert result.confidence == 1.0
    assert result.method == "exact"


# --- Step 3: Fuzzy match ---

@pytest.mark.anyio
async def test_fuzzy_match_above_threshold():
    svc = NormalizerService({
        "PARACETAMOL 500MG": "drug-abc",
        "AMOXICILLIN 250MG": "drug-def",
    })
    # "PARCETAMOL" is a typo — won't exact match, but fuzzy will catch it
    result = await svc.normalize("Parcetamol 500mg Tablet")
    assert result.drug_id == "drug-abc"
    assert result.confidence >= 0.85
    assert result.method == "fuzzy"


@pytest.mark.anyio
async def test_fuzzy_match_below_threshold_falls_through():
    svc = NormalizerService({"PARACETAMOL 500MG": "drug-abc"})
    with patch.object(svc, "_rxnorm_lookup", new_callable=AsyncMock, return_value=None):
        result = await svc.normalize("XYZNONEXISTENT DRUG")
    assert result.method in ("rxnorm", "manual")


# --- Step 5: Salt match ---

@pytest.mark.anyio
async def test_salt_match():
    svc = NormalizerService({})
    with patch.object(svc, "_rxnorm_lookup", new_callable=AsyncMock, return_value=None):
        result = await svc.normalize(
            "Unknown Brand 500mg",
            salt="Paracetamol",
            salt_drug_map={"PARACETAMOL": "drug-abc"},
        )
    assert result.drug_id == "drug-abc"
    assert result.confidence == 0.7
    assert result.method == "salt"


# --- Step 6: Manual queue ---

@pytest.mark.anyio
async def test_no_match_returns_manual():
    svc = NormalizerService({})
    with patch.object(svc, "_rxnorm_lookup", new_callable=AsyncMock, return_value=None):
        result = await svc.normalize("COMPLETELY UNKNOWN DRUG")
    assert result.drug_id is None
    assert result.confidence == 0.0
    assert result.method == "manual"


# --- Cache ---

def test_cache_size():
    svc = NormalizerService({"A": "1", "B": "2"})
    assert svc.cache_size == 2


def test_set_cache():
    svc = NormalizerService({})
    svc.set_cache({"X": "99"})
    assert svc.cache_size == 1
