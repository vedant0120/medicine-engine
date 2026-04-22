"""6-step drug name normalization pipeline.

Steps: clean → exact match → fuzzy match (RapidFuzz) → RxNorm API → salt match → manual queue.
Each result carries a confidence score.
"""
import re
import logging
from dataclasses import dataclass

import httpx
from rapidfuzz import process, fuzz

logger = logging.getLogger(__name__)


@dataclass
class NormalizationResult:
    drug_id: str | None
    confidence: float
    method: str  # exact, fuzzy, rxnorm, salt, manual


def clean_drug_name(raw_name: str) -> str:
    """Step 1: Clean and standardize a raw drug name."""
    name = raw_name.upper().strip()
    for suffix in [
        "TABLET", "TAB", "CAPSULE", "CAP", "SYRUP", "SYR",
        "INJECTION", "INJ", "CREAM", "OINTMENT", "DROP", "DROPS",
        "GEL", "SOLUTION", "SUSPENSION", "POWDER", "INHALER", "SPRAY",
    ]:
        name = re.sub(rf"\b{suffix}S?\b", "", name)
    # Standardize strength notation: "500 mg" → "500MG"
    name = re.sub(r"(\d+)\s*(MG|ML|MCG|GM|G|IU)", r"\1\2", name)
    # Remove special characters except alphanumeric, spaces, dots
    name = re.sub(r"[^A-Z0-9\s.]", "", name)
    # Collapse whitespace
    name = re.sub(r"\s+", " ", name).strip()
    return name


class NormalizerService:
    """Drug name normalization with 6-step pipeline."""

    def __init__(self, drug_names_cache: dict[str, str] | None = None):
        """
        Args:
            drug_names_cache: dict mapping cleaned_name → drug_id.
                              Load from DB on startup.
        """
        self._cache = drug_names_cache or {}

    @property
    def cache_size(self) -> int:
        return len(self._cache)

    def set_cache(self, cache: dict[str, str]) -> None:
        self._cache = cache

    async def normalize(
        self,
        raw_name: str,
        salt: str | None = None,
        salt_drug_map: dict[str, str] | None = None,
    ) -> NormalizationResult:
        """Run the 6-step normalization pipeline."""
        cleaned = clean_drug_name(raw_name)

        # Step 2: Exact match
        if cleaned in self._cache:
            return NormalizationResult(
                drug_id=self._cache[cleaned],
                confidence=1.0,
                method="exact",
            )

        # Step 3: Fuzzy match
        if self._cache:
            match = process.extractOne(
                cleaned,
                list(self._cache.keys()),
                scorer=fuzz.token_sort_ratio,
                score_cutoff=85,
            )
            if match:
                matched_name, score, _ = match
                return NormalizationResult(
                    drug_id=self._cache[matched_name],
                    confidence=score / 100,
                    method="fuzzy",
                )

        # Step 4: RxNorm API lookup
        rxnorm_result = await self._rxnorm_lookup(cleaned)
        if rxnorm_result and rxnorm_result in self._cache.values():
            return NormalizationResult(
                drug_id=rxnorm_result,
                confidence=0.8,
                method="rxnorm",
            )

        # Step 5: Salt composition match
        if salt and salt_drug_map:
            salt_upper = salt.strip().upper()
            if salt_upper in salt_drug_map:
                return NormalizationResult(
                    drug_id=salt_drug_map[salt_upper],
                    confidence=0.7,
                    method="salt",
                )

        # Step 6: Manual review queue
        return NormalizationResult(
            drug_id=None,
            confidence=0.0,
            method="manual",
        )

    async def _rxnorm_lookup(self, drug_name: str) -> str | None:
        """Look up RxNorm CUI for a drug name."""
        try:
            url = f"https://rxnav.nlm.nih.gov/REST/rxcui.json?name={drug_name}"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, timeout=10)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                cuis = data.get("idGroup", {}).get("rxnormId", [])
                return cuis[0] if cuis else None
        except Exception:
            logger.debug("RxNorm lookup failed for: %s", drug_name)
            return None
