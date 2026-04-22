from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.utils.cache import _hash_args
from app.utils.typesense_sync import COLLECTION_SCHEMA, COLLECTION_NAME


# --- Cache utility tests ---

def test_hash_args_deterministic():
    h1 = _hash_args(("a", "b"), {"c": 1})
    h2 = _hash_args(("a", "b"), {"c": 1})
    assert h1 == h2


def test_hash_args_different_for_different_input():
    h1 = _hash_args(("a",), {})
    h2 = _hash_args(("b",), {})
    assert h1 != h2


# --- Typesense schema tests ---

def test_collection_schema_has_required_fields():
    field_names = {f["name"] for f in COLLECTION_SCHEMA["fields"]}
    assert "canonical_name" in field_names
    assert "salt_composition" in field_names
    assert "dpco_scheduled" in field_names
    assert "lowest_price" in field_names


def test_collection_name():
    assert COLLECTION_NAME == "drugs"


# --- Search API endpoint tests ---

MOCK_SEARCH_RESULT = {
    "hits": [
        {
            "document": {
                "id": "abc-123",
                "canonical_name": "Paracetamol 500mg",
                "brand_name": "Crocin",
                "salt_composition": "Paracetamol",
                "dosage_form": "tablet",
                "strength": "500mg",
                "manufacturer": "GSK",
                "is_generic": False,
                "dpco_scheduled": True,
                "lowest_price": 12.5,
            },
            "highlights": [{"snippet": "<mark>Paracetamol</mark> 500mg"}],
        }
    ],
    "found": 1,
    "facet_counts": [],
}


@pytest.mark.anyio
async def test_search_endpoint_returns_results():
    mock_client = MagicMock()
    mock_client.collections.__getitem__.return_value.documents.search.return_value = MOCK_SEARCH_RESULT

    with (
        patch("app.services.search_service.get_typesense_client", return_value=mock_client),
        patch("app.utils.cache.get_redis", new_callable=AsyncMock, return_value=AsyncMock(get=AsyncMock(return_value=None), setex=AsyncMock())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/v1/search?q=paracetamol")

    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["results"][0]["canonical_name"] == "Paracetamol 500mg"


@pytest.mark.anyio
async def test_search_empty_query_returns_422():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/search?q=")
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_autocomplete_endpoint():
    mock_client = MagicMock()
    mock_client.collections.__getitem__.return_value.documents.search.return_value = {
        "hits": [
            {
                "document": {"id": "1", "canonical_name": "Paracetamol 500mg", "brand_name": "Crocin", "dosage_form": "tablet", "strength": "500mg"},
                "highlights": [{"snippet": "<mark>Para</mark>cetamol"}],
            }
        ],
        "found": 1,
    }

    with (
        patch("app.services.search_service.get_typesense_client", return_value=mock_client),
        patch("app.utils.cache.get_redis", new_callable=AsyncMock, return_value=AsyncMock(get=AsyncMock(return_value=None), setex=AsyncMock())),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/v1/search/autocomplete?q=para")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data["suggestions"]) == 1
    assert data["suggestions"][0]["name"] == "Paracetamol 500mg"
