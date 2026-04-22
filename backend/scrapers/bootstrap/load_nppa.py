"""Match NPPA ceiling prices to drugs in the database."""
import logging

import pandas as pd
from rapidfuzz import fuzz, process

logger = logging.getLogger(__name__)


def match_nppa_to_drugs(
    nppa_df: pd.DataFrame,
    drug_names: list[str],
    threshold: int = 85,
) -> list[dict]:
    """Match NPPA entries to drug names using exact + fuzzy matching.

    Returns list of dicts: {nppa_name, matched_name, ceiling_price, method, score}
    """
    results = []

    drug_names_upper = {n.upper(): n for n in drug_names}

    for _, row in nppa_df.iterrows():
        nppa_name = str(row.get("drug_name", "")).strip()
        ceiling_price = row.get("ceiling_price")
        if not nppa_name or pd.isna(ceiling_price):
            continue

        # Step 1: Exact match
        if nppa_name.upper() in drug_names_upper:
            results.append({
                "nppa_name": nppa_name,
                "matched_name": drug_names_upper[nppa_name.upper()],
                "ceiling_price": float(ceiling_price),
                "method": "exact",
                "score": 100,
            })
            continue

        # Step 2: Fuzzy match
        match = process.extractOne(
            nppa_name.upper(),
            list(drug_names_upper.keys()),
            scorer=fuzz.token_sort_ratio,
            score_cutoff=threshold,
        )
        if match:
            matched_upper, score, _ = match
            results.append({
                "nppa_name": nppa_name,
                "matched_name": drug_names_upper[matched_upper],
                "ceiling_price": float(ceiling_price),
                "method": "fuzzy",
                "score": score,
            })
        else:
            logger.warning("No match for NPPA drug: %s", nppa_name)
            results.append({
                "nppa_name": nppa_name,
                "matched_name": None,
                "ceiling_price": float(ceiling_price),
                "method": "unmatched",
                "score": 0,
            })

    matched = sum(1 for r in results if r["matched_name"])
    logger.info("NPPA matching: %d/%d matched", matched, len(results))
    return results


def load_nppa_csv(csv_path: str) -> pd.DataFrame:
    """Load NPPA ceiling price CSV."""
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip().str.lower()
    return df
