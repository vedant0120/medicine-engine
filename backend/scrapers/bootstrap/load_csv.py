"""Load Indian Medicine Dataset CSV into the drugs table."""
import re
import logging

import pandas as pd

logger = logging.getLogger(__name__)

DOSAGE_FORMS = {
    "tablet", "capsule", "syrup", "injection", "cream",
    "ointment", "drops", "powder", "gel", "solution", "inhaler",
    "spray", "suspension", "lotion", "suppository",
}


def extract_strength(name: str) -> str | None:
    """Extract strength like '500mg', '10ml' from drug name."""
    match = re.search(r"(\d+(?:\.\d+)?\s*(?:mg|ml|mcg|gm|g|iu|%))\b", name, re.IGNORECASE)
    return match.group(1).strip().lower() if match else None


def normalize_dosage_form(raw: str | None) -> str:
    """Normalize dosage form to a standard lowercase value."""
    if not raw:
        return "other"
    lower = raw.strip().lower()
    for form in DOSAGE_FORMS:
        if form in lower:
            return form
    return "other"


def detect_generic(name: str, salt: str | None, manufacturer: str | None) -> bool:
    """Detect if a drug is likely generic."""
    if manufacturer and "jan aushadhi" in manufacturer.lower():
        return True
    if salt and name and salt.strip().lower() == name.strip().lower():
        return True
    return False


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and normalize the raw CSV dataframe."""
    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()

    # Map common column name variants
    col_map = {}
    for col in df.columns:
        if col in ("name", "medicine_name", "drug_name"):
            col_map[col] = "name"
        elif col in ("salt_composition", "composition", "salt", "short_composition1"):
            col_map[col] = "salt_composition"
        elif col in ("price", "mrp", "price(₹)"):
            col_map[col] = "price"
        elif col in ("manufacturer_name", "manufacturer"):
            col_map[col] = "manufacturer"
        elif col in ("type", "dosage_form", "medicine_type"):
            col_map[col] = "dosage_form"
    df = df.rename(columns=col_map)

    # Drop rows without a name
    df = df.dropna(subset=["name"])

    # Strip whitespace
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    # Extract strength from name
    df["strength"] = df["name"].apply(extract_strength)

    # Normalize dosage form
    if "dosage_form" in df.columns:
        df["dosage_form"] = df["dosage_form"].apply(normalize_dosage_form)
    else:
        df["dosage_form"] = "other"

    # Detect generics
    df["is_generic"] = df.apply(
        lambda r: detect_generic(r["name"], r.get("salt_composition"), r.get("manufacturer")),
        axis=1,
    )

    # Deduplicate
    dedup_cols = ["name", "dosage_form", "strength", "manufacturer"]
    existing = [c for c in dedup_cols if c in df.columns]
    df = df.drop_duplicates(subset=existing, keep="first")

    return df


def load_csv(csv_path: str) -> pd.DataFrame:
    """Load and clean a medicine CSV file. Returns cleaned DataFrame."""
    logger.info("Reading CSV: %s", csv_path)
    df = pd.read_csv(csv_path, low_memory=False)
    logger.info("Raw rows: %d", len(df))

    df = clean_dataframe(df)
    logger.info("Cleaned rows: %d", len(df))

    return df
