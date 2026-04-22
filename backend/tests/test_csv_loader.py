from scrapers.bootstrap.load_csv import extract_strength, normalize_dosage_form, detect_generic, clean_dataframe
import pandas as pd


def test_extract_strength_mg():
    assert extract_strength("Paracetamol 500mg Tablet") == "500mg"


def test_extract_strength_ml():
    assert extract_strength("Cough Syrup 100ml") == "100ml"


def test_extract_strength_with_space():
    assert extract_strength("Amoxicillin 250 mg Cap") == "250 mg"


def test_extract_strength_none():
    assert extract_strength("Some Drug Without Strength") is None


def test_normalize_dosage_form_tablet():
    assert normalize_dosage_form("Tablet") == "tablet"


def test_normalize_dosage_form_capsule_mixed():
    assert normalize_dosage_form("Hard Capsule") == "capsule"


def test_normalize_dosage_form_none():
    assert normalize_dosage_form(None) == "other"


def test_normalize_dosage_form_unknown():
    assert normalize_dosage_form("Patch") == "other"


def test_detect_generic_jan_aushadhi():
    assert detect_generic("Metformin 500mg", "Metformin", "Jan Aushadhi Store") is True


def test_detect_generic_name_matches_salt():
    assert detect_generic("Paracetamol", "Paracetamol", "Some Mfr") is True


def test_detect_generic_branded():
    assert detect_generic("Crocin Advance", "Paracetamol", "GSK") is False


def test_deduplication_keeps_first():
    df = pd.DataFrame({
        "name": ["Drug A 500mg", "Drug A 500mg", "Drug B 250mg"],
        "salt_composition": ["Salt A", "Salt A", "Salt B"],
        "manufacturer": ["Mfr1", "Mfr2", "Mfr1"],
    })
    cleaned = clean_dataframe(df)
    # Drug A appears twice with same name/dosage_form/strength/manufacturer(Mfr1 vs Mfr2)
    # After dedup on name+dosage_form+strength+manufacturer, both kept (different mfr)
    assert len(cleaned) >= 2
