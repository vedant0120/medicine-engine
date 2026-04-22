"""Typesense client, collection management, and PostgreSQL sync."""
import logging

import typesense

from app.config import settings

logger = logging.getLogger(__name__)

COLLECTION_NAME = "drugs"

COLLECTION_SCHEMA = {
    "name": COLLECTION_NAME,
    "fields": [
        {"name": "id", "type": "string"},
        {"name": "canonical_name", "type": "string", "sort": True},
        {"name": "brand_name", "type": "string", "optional": True},
        {"name": "salt_composition", "type": "string", "optional": True},
        {"name": "dosage_form", "type": "string", "facet": True, "optional": True},
        {"name": "strength", "type": "string", "facet": True, "optional": True},
        {"name": "manufacturer", "type": "string", "facet": True, "optional": True},
        {"name": "is_generic", "type": "bool", "facet": True},
        {"name": "dpco_scheduled", "type": "bool", "facet": True},
        {"name": "lowest_price", "type": "float", "sort": True, "optional": True},
        {"name": "pharmacy_count", "type": "int32", "sort": True, "optional": True},
        {"name": "aliases", "type": "string[]", "optional": True},
        {"name": "updated_at", "type": "int64"},
    ],
    "default_sorting_field": "canonical_name",
    "token_separators": ["-", "+", "/"],
    "symbols_to_index": ["+"],
}


def get_typesense_client() -> typesense.Client:
    return typesense.Client({
        "nodes": [{"host": settings.TYPESENSE_HOST, "port": str(settings.TYPESENSE_PORT), "protocol": "http"}],
        "api_key": settings.TYPESENSE_API_KEY,
        "connection_timeout_seconds": 5,
    })


def ensure_collection(client: typesense.Client) -> None:
    """Create the drugs collection if it doesn't exist."""
    try:
        client.collections[COLLECTION_NAME].retrieve()
        logger.info("Collection '%s' already exists", COLLECTION_NAME)
    except typesense.exceptions.ObjectNotFound:
        client.collections.create(COLLECTION_SCHEMA)
        logger.info("Created collection '%s'", COLLECTION_NAME)


def sync_drugs_to_typesense(client: typesense.Client, documents: list[dict]) -> int:
    """Upsert drug documents into Typesense. Returns count of imported docs."""
    if not documents:
        return 0
    results = client.collections[COLLECTION_NAME].documents.import_(
        documents, {"action": "upsert"}
    )
    success = sum(1 for r in results if isinstance(r, dict) and r.get("success", True))
    logger.info("Synced %d/%d documents to Typesense", success, len(documents))
    return success
